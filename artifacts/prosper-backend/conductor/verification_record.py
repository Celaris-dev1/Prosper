"""
Verification Record — CC0-V2 Evidence Core
==========================================
Immutable evidence objects that form the single source of truth for every
verification decision. No state transition happens without one of these.
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Literal, Optional


@dataclass(frozen=True)  # immutable
class CheckResult:
    """Result of a single deterministic check."""
    name: str
    tool: str
    exit_code: int
    stdout_excerpt: str      # truncated, not full dump
    stderr_excerpt: str
    duration_ms: int


@dataclass(frozen=True)  # immutable
class LevelResult:
    """Aggregated result for one verification level (L1-L4)."""
    level: int                                          # 1..4
    verdict: Literal["PASS", "FAIL", "ADVISORY_FAIL"]
    checks: list[CheckResult]
    timestamp: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())


@dataclass(frozen=True)
class VerificationRecord:
    """
    Complete evidence record for a unit's verification.
    Immutable — a new record is created for each verification cycle.
    """
    unit_id: str
    input_hash: str           # sha256 of the unit's generated file contents
    levels: dict[int, LevelResult]     # {1: LevelResult, 2: LevelResult, ...}
    patch_rounds: int = 0

    def meets_tier(self, tier: int) -> bool:
        """Check if this record satisfies REQUIRED_LEVELS for the given tier."""
        from conductor.required_levels import REQUIRED_LEVELS
        required = REQUIRED_LEVELS.get(tier, {1, 2})
        for lvl in required:
            result = self.levels.get(lvl)
            if result is None or result.verdict == "FAIL":
                return False
        return True

    def to_json(self) -> str:
        """Serialize to JSON for disk storage."""
        data = {
            "unit_id": self.unit_id,
            "input_hash": self.input_hash,
            "patch_rounds": self.patch_rounds,
            "levels": {
                str(lvl): {
                    "level": res.level,
                    "verdict": res.verdict,
                    "timestamp": res.timestamp,
                    "checks": [
                        {
                            "name": c.name,
                            "tool": c.tool,
                            "exit_code": c.exit_code,
                            "stdout_excerpt": c.stdout_excerpt,
                            "stderr_excerpt": c.stderr_excerpt,
                            "duration_ms": c.duration_ms,
                        }
                        for c in res.checks
                    ],
                }
                for lvl, res in self.levels.items()
            },
        }
        return json.dumps(data, separators=(",", ":"))

    @classmethod
    def from_json(cls, data: str) -> "VerificationRecord":
        """Deserialize from JSON."""
        obj = json.loads(data)
        levels = {}
        for lvl_str, res in obj.get("levels", {}).items():
            lvl = int(lvl_str)
            checks = [CheckResult(**c) for c in res.get("checks", [])]
            levels[lvl] = LevelResult(
                level=res["level"],
                verdict=res["verdict"],
                checks=checks,
                timestamp=res.get("timestamp", datetime.now(timezone.utc).isoformat()),
            )
        return cls(
            unit_id=obj["unit_id"],
            input_hash=obj["input_hash"],
            levels=levels,
            patch_rounds=obj.get("patch_rounds", 0),
        )


# ──────────────────────────────────────────────────────────────────────────────
# Persistence helpers
# ──────────────────────────────────────────────────────────────────────────────

_VERIFICATION_ROOT = Path("data/verification")


def _record_path(unit_id: str, input_hash: str) -> Path:
    """Get the filesystem path for a verification record."""
    return _VERIFICATION_ROOT / unit_id / f"{input_hash}.json"


def compute_input_hash(unit_dir: Path, unit_id: str = "", project_id: str = "") -> str:
    """
    Compute the verification-record key for a unit's output.

    The hash includes the unit_id (and, when available, project_id) explicitly so
    that identical/empty outputs from DIFFERENT units never collide on the same
    key. The old content-only hash produced `e3b0c442...` (SHA256 of nothing)
    for every unit with no files yet, so units silently reused each other's
    records via the cache.
    """
    hasher = hashlib.sha256()
    # Namespace: unit identity first, then the material content.
    if unit_id:
        hasher.update(unit_id.encode())
        hasher.update(b"\0")
    if project_id:
        hasher.update(project_id.encode())
        hasher.update(b"\0")
    if unit_dir and unit_dir.exists():
        for path in sorted(unit_dir.rglob("*")):
            if path.is_file():
                hasher.update(path.read_bytes())
                hasher.update(b"\0")
    return hasher.hexdigest()


def is_empty_output(unit_dir: Path) -> bool:
    """True when a unit produced no cacheable files (empty output is not a valid cache result)."""
    if not unit_dir or not unit_dir.exists():
        return True
    for path in unit_dir.rglob("*"):
        if path.is_file():
            return False
    return True


async def save_verification_record(record: VerificationRecord) -> None:
    """Persist a VerificationRecord to disk."""
    path = _record_path(record.unit_id, record.input_hash)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(record.to_json(), encoding="utf-8")


async def load_verification_record(unit_id: str, input_hash: str) -> Optional[VerificationRecord]:
    """Load a VerificationRecord from disk, if it exists."""
    path = _record_path(unit_id, input_hash)
    if not path.exists():
        return None
    try:
        return VerificationRecord.from_json(path.read_text(encoding="utf-8"))
    except Exception:
        return None


def clear_verification_records(unit_id: str) -> int:
    """Delete every cached verification record for a unit.

    Used by the post-build regen loop: before re-arming a unit PENDING for a
    real regeneration, its old APPROVED record must be invalidated. Otherwise
    the verification cache (keyed by unchanged on-disk content) short-circuits
    and re-approves the stale bad output without ever re-running the LLM,
    defeating always-regen. Returns how many files were removed.
    """
    root = _VERIFICATION_ROOT / unit_id
    if not root.is_dir():
        return 0
    removed = 0
    for p in root.glob("*.json"):
        try:
            p.unlink(missing_ok=True)
            removed += 1
        except OSError:
            pass
    return removed


async def get_or_compute_record(
    unit_id: str,
    unit_dir: Path,
    compute_fn,
) -> VerificationRecord:
    """
    Get cached record for this input_hash, or compute and cache a new one.
    `compute_fn` is an async callable that returns a VerificationRecord.
    """
    if is_empty_output(unit_dir):
        # Empty output is not a cacheable result — never return a sibling's
        # cached verdict for a unit that produced nothing.
        input_hash = compute_input_hash(unit_dir, unit_id)
        record_path = _record_path(unit_id, input_hash)
        if record_path.exists():
            record_path.unlink(missing_ok=True)
        return await compute_fn(unit_id, input_hash)
    input_hash = compute_input_hash(unit_dir, unit_id)
    cached = await load_verification_record(unit_id, input_hash)
    if cached is not None:
        return cached
    record = await compute_fn(unit_id, input_hash)
    await save_verification_record(record)
    return record
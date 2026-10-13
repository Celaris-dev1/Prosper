"""
CC5-V2 — Verification Pipeline Wiring

Wires L1-L4 verification levels into the build pipeline with proper
failure routing, patch budgets, and end-to-end enforcement.

This is the final piece that connects CC0-V2 through CC4-V2 into a working
verification pipeline.
"""

from typing import Dict, List, Optional, Callable
from dataclasses import dataclass
from conductor.models import Unit, UnitState
from conductor.verification_record import VerificationRecord, LevelResult
from conductor.state_machine import transition
from conductor.required_levels import REQUIRED_LEVELS
from conductor.verify_l3 import verify_l3 as verify_l3_implementation
import asyncio
import hashlib
import inspect
import json
from pathlib import Path


async def _maybe_await(fn_or_coro):
    """The verification callbacks in this module may be sync or async. Await
    when a coroutine was supplied so both paths behave identically."""
    result = fn_or_coro
    if inspect.isawaitable(result):
        result = await result
    return result


"""
CC5-V2 — Verification Pipeline Wiring

Wires L1-L4 verification levels into the build pipeline with proper
failure routing, patch budgets, and end-to-end enforcement.

This is the final piece that connects CC0-V2 through CC4-V2 into a working
verification pipeline.
"""

from typing import Dict, List, Optional, Callable
from dataclasses import dataclass
from conductor.models import Unit, UnitState
from conductor.verification_record import VerificationRecord, LevelResult
from conductor.state_machine import transition
from conductor.required_levels import REQUIRED_LEVELS
from conductor.verify_l3 import verify_l3 as verify_l3_implementation
from conductor.verifier.l4_semantic import get_rubric_for_genre, extract_code_for_judge, strip_comments, run_quorum, call_judge
import asyncio
import hashlib
import json
from pathlib import Path


def verify_l1_adapter(unit) -> LevelResult:
    """
    Adapter for L1 verification that bridges the interface mismatch.

    Real verify_l1 signature: verify_l1(unit, unit_dir: Path, config: Optional[L1CheckConfig] = None) -> LevelResult
    Wiring expects: verify_l1(unit) -> LevelResult
    """
    import asyncio
    from conductor.verify_l1 import verify_l1
    from conductor.verification_record import CheckResult
    from pathlib import Path

    try:
        # Get unit directory - typically workspace_root / unit.id
        unit_dir = Path("data/conductor") / unit.id
        if not unit_dir.exists():
            # Try alternative locations
            unit_dir = Path(".") / unit.id
        if not unit_dir.exists():
            unit_dir = Path("data") / unit.id

        # Run actual L1 verification (async)
        return asyncio.run(verify_l1(unit, unit_dir))
    except Exception as e:
        # Return a failing result if L1 can't run
        check = CheckResult(
            name="l1_adapter_error",
            tool="verify_l1_adapter",
            exit_code=1,
            stdout_excerpt="",
            stderr_excerpt=f"L1 adapter error: {str(e)}",
            duration_ms=0
        )
        return LevelResult(level=1, verdict="FAIL", checks=[check])


def verify_l2_adapter(unit) -> LevelResult:
    """
    Adapter for L2 verification that bridges the interface mismatch.

    Real verify_l2 signature: verify_l2(unit, test_file_map: Dict[str, str], unit_dir: Path) -> VerificationRecord
    Wiring expects: verify_l2(unit) -> LevelResult
    """
    import asyncio
    from conductor.verify_l2 import verify_l2 as verify_l2_impl
    from conductor.verification_record import CheckResult, LevelResult
    from pathlib import Path

    try:
        # Get unit directory
        unit_dir = Path("data/conductor") / unit.id
        if not unit_dir.exists():
            unit_dir = Path(".") / unit.id
        if not unit_dir.exists():
            unit_dir = Path("data") / unit.id

        # Build test_file_map from unit's test files
        test_file_map = {}
        # In a real implementation, this would be populated from the test planner
        # For now, we'll check if there are any test files
        test_files = list(unit_dir.rglob("*test*.py")) + list(unit_dir.rglob("*_test.py"))
        for test_file in test_files:
            rel_path = str(test_file.relative_to(unit_dir))
            test_file_map[rel_path] = str(test_file)

        # Run actual L2 verification (async) - returns VerificationRecord
        record = asyncio.run(verify_l2_impl(unit, test_file_map, unit_dir))

        # Extract L2 LevelResult from the VerificationRecord
        l2_result = record.levels.get(2)
        if l2_result:
            return l2_result
        else:
            # No L2 result in record
            check = CheckResult(
                name="l2_adapter_error",
                tool="verify_l2_adapter",
                exit_code=1,
                stdout_excerpt="",
                stderr_excerpt="No L2 result in VerificationRecord",
                duration_ms=0
            )
            return LevelResult(level=2, verdict="FAIL", checks=[check])
    except Exception as e:
        # Return a failing result if L2 can't run
        check = CheckResult(
            name="l2_adapter_error",
            tool="verify_l2_adapter",
            exit_code=1,
            stdout_excerpt="",
            stderr_excerpt=f"L2 adapter error: {str(e)}",
            duration_ms=0
        )
        return LevelResult(level=2, verdict="FAIL", checks=[check])


def verify_l3_adapter(unit) -> LevelResult:
    """
    Adapter for L3 verification that bridges the interface mismatch.

    Real verify_l3 signatures:
    - verify_l3(ir: Dict, compose_path: str, contracts: Dict) -> LevelResult
    - L3Verifier.verify_l3() -> LevelResult
    Wiring expects: verify_l3(unit) -> LevelResult
    """
    from conductor.verify_l3 import verify_l3 as verify_l3_impl
    from conductor.verification_record import CheckResult

    try:
        # Get unit directory — same resolution as the gate probe / L4 adapter,
        # so all three read the same built unit on disk.
        unit_dir = _resolve_unit_dir(unit)

        # Find docker-compose.yml
        compose_files = list(unit_dir.rglob("docker-compose*.yml"))
        if not compose_files:
            compose_files = list(unit_dir.rglob("docker-compose*.yaml"))
        compose_path = str(compose_files[0]) if compose_files else ""

        # Get IR and contracts from unit (simplified)
        ir = getattr(unit, 'ir', {})
        contracts = getattr(unit, 'contracts', {})

        # Run actual L3 verification
        return verify_l3_impl(ir, compose_path, contracts)
    except Exception as e:
        # Return a failing result if L3 can't run
        check = CheckResult(
            name="l3_adapter_error",
            tool="verify_l3_adapter",
            exit_code=1,
            stdout_excerpt="",
            stderr_excerpt=f"L3 adapter error: {str(e)}",
            duration_ms=0
        )
        return LevelResult(level=3, verdict="FAIL", checks=[check])


def verify_l4_adapter(unit, transcript: Optional[str] = None) -> LevelResult:
    """
    Adapter for L4 verification that wraps the L4 semantic verification from l4_semantic.py.

    Real L4 verification is in conductor.verifier.l4_semantic with run_quorum, call_judge, etc.
    Wiring expects: verify_l4(unit) -> LevelResult

    `transcript` (Phase 4 §6.4): optional real browser-play transcript / probe evidence.
    When provided it is passed to the judge so L4 evaluates runtime behavior, not just
    source text. If omitted, L4 falls back to source-only judging (no fabricated evidence).
    """
    from conductor.verification_record import LevelResult, CheckResult
    from conductor.verifier.l4_semantic import get_rubric_for_genre, extract_code_for_judge, run_quorum, call_judge, build_judge_prompt, strip_comments, _detect_language_from_unit
    from pathlib import Path
    import asyncio
    import hashlib
    import json

    try:
        # Get unit directory. Built units live under data/conductor/projects/<pid>/units/<unit_id>
        # (plan.spec.id is the project id; service.py also synthesizes it). Fall back to a glob
        # over all projects (picks the newest matching unit) and then the legacy flat layout.
        project_id = getattr(getattr(unit, "plan", None), "spec", None)
        if project_id is not None:
            project_id = getattr(project_id, "id", None)
        unit_dir = None
        if project_id:
            candidate = Path("data/conductor") / "projects" / str(project_id) / "units" / unit.id
            if candidate.exists():
                unit_dir = candidate
        if unit_dir is None:
            projects_root = Path("data/conductor") / "projects"
            if projects_root.exists():
                hits = sorted(
                    projects_root.glob(f"*/units/{unit.id}"),
                    key=lambda p: (p.stat().st_mtime if p.exists() else 0),
                    reverse=True,
                )
                if hits:
                    unit_dir = hits[0]
        if unit_dir is None:
            candidate = Path("data/conductor") / unit.id
            unit_dir = candidate if candidate.exists() else None
        if unit_dir is None:
            unit_dir = Path("data") / unit.id
        unit_dir = unit_dir if unit_dir.exists() else Path("data") / unit.id

        # Extract code for judge (stripped of comments)
        genre = getattr(unit, 'genre', 'default')
        # v1.txt §2.2: detect language from unit.platform, don't hardcode python.
        _lang = _detect_language_from_unit(unit)
        code_files = extract_code_for_judge(unit, unit_dir, _lang)

        # Get rubric for genre
        rubric = get_rubric_for_genre(genre)

        # --- Load the unit's REAL verification evidence (L1/L2) and build L3 entry. ---
        # L4 must judge with the tier evidence the pipeline actually produced, not
        # fabricated passes. Records are persisted to data/verification/<unit_id>/<hash>.json.
        # If no record exists for this unit, we surface that as a hard error instead of
        # inventing an L1/L2 pass, so an L4 PASS can never rest on evidence that isn't there.
        from conductor.verification_record import (
            LevelResult, CheckResult, VerificationRecord, compute_input_hash, _record_path,
        )
        # Load the unit's REAL verification record synchronously. `load_verification_record`
        # is async (awaited inside the pipeline); this adapter is sync, so we read the file
        # directly. Mirror get_or_compute_record: empty output -> hashed key doesn't exist,
        # so scan the unit's record dir as a fallback.
        record_file = _record_path(unit.id, compute_input_hash(unit_dir, unit.id))
        if not record_file.exists():
            rec_dir = _record_path(unit.id, "").parent
            hits = sorted(rec_dir.glob("*.json")) if rec_dir.exists() else []
            record_file = hits[-1] if hits else None
        loaded = None
        if record_file is not None and record_file.exists():
            try:
                loaded = VerificationRecord.from_json(record_file.read_text(encoding="utf-8"))
            except Exception:
                loaded = None

        if loaded is None or loaded.unit_id != unit.id:
            # No record on disk for this unit -> L4 has no evidence to judge. Return a
            # verdict that flags the gap rather than silently passing.
            check = CheckResult(
                name="l4_evidence_gap",
                tool="verify_l4_adapter",
                exit_code=2,
                stdout_excerpt="",
                stderr_excerpt=f"No verification record on disk for unit '{unit.id}'; L4 cannot judge without L1/L2 evidence.",
                duration_ms=0,
            )
            return LevelResult(level=4, verdict="FAIL", checks=[check])

        l1_result = loaded.levels.get(1) or LevelResult(level=1, verdict="SKIP", checks=[], timestamp="")
        l2_result = loaded.levels.get(2) or LevelResult(level=2, verdict="SKIP", checks=[], timestamp="")

        # L3 is run post-merge at the project level (conductor/service.py wires the real
        # verify_l3 closure). There is no per-unit L3 record yet; synthesize a neutral
        # marker so the prompt reflects that L3 coverage is project-level, not unit-level.
        l3_result = LevelResult(level=3, verdict="NOT_RUN", checks=[], timestamp="")

        prompt = build_judge_prompt(
            unit=unit,
            plan={},
            ir={},
            l1_result=l1_result,
            l2_result=l2_result,
            l3_result=l3_result,
            unit_dir=unit_dir,
            language=_lang,  # v1.txt §2.2: detected from unit.platform
            rubric=rubric,
            transcript=transcript,  # Phase 4 §6.4: real play evidence, may be None
        )

        # Create content hash for caching
        content_hash = hashlib.sha256(prompt.encode()).hexdigest()

        # Run quorum (this handles caching internally).
        # `run_quorum` is an async coroutine; `asyncio.run` would return a coroutine
        # OBJECT (not the awaited result) here because this adapter is sync. Drive it
        # with an explicit event loop so we actually get the awaited dict.
        loop = asyncio.new_event_loop()
        try:
            result = loop.run_until_complete(run_quorum(prompt, rubric, content_hash))
        finally:
            loop.close()

        # Convert quorum result to LevelResult
        check = CheckResult(
            name="l4_semantic_verification",
            tool="L4Quorum",
            exit_code=0 if result.get("verdict") == "PASS" else 1,
            stdout_excerpt=result.get("reasoning", "")[:500],
            stderr_excerpt=json.dumps(result, indent=2)[:500],
            duration_ms=result.get("duration_ms", 0)
        )

        verdict = result.get("verdict", "FAIL")
        return LevelResult(
            level=4,
            verdict=verdict,
            checks=[check]
        )
    except Exception as e:
        # Return a failing result if L4 can't run
        check = CheckResult(
            name="l4_adapter_error",
            tool="verify_l4_adapter",
            exit_code=1,
            stdout_excerpt="",
            stderr_excerpt=f"L4 adapter error: {str(e)}",
            duration_ms=0
        )
        return LevelResult(level=4, verdict="FAIL", checks=[check])


def verify_l3_wrapper(unit) -> LevelResult:
    """
    Wrapper for L3 verification that adapts to the verification pipeline.

    This is a simplified version that will be enhanced when the full
    integrator and contract system is available.
    """
    # Use the new adapter
    return verify_l3_adapter(unit)


# Patch budget configuration
PATCH_BUDGETS = {
    1: 3,  # L1: 3 patch attempts
    2: 2,  # L2: 2 patch attempts
    3: 0,  # L3: No auto-patch on merged output
    4: 0,  # L4: No auto-patch (human review only)
}


@dataclass
class PatchAttempt:
    """Track a single patch attempt"""
    level: int
    attempt_number: int
    failure_reason: str
    patch_prompt: str


def _resolve_unit_dir(unit) -> Path:
    """Resolve a built unit's directory (projects/<pid>/units/<unit_id>,
    falling back to the legacy flat layout). Shared by the gate's cache probe and
    the L4 adapter so both key on the same on-disk path."""
    project_id = None
    plan_spec = getattr(getattr(unit, "plan", None), "spec", None)
    if plan_spec is not None:
        project_id = getattr(plan_spec, "id", None)
    if project_id:
        candidate = Path("data/conductor") / "projects" / str(project_id) / "units" / unit.id
        if candidate.exists():
            return candidate
    projects_root = Path("data/conductor") / "projects"
    if projects_root.exists():
        hits = sorted(
            projects_root.glob(f"*/units/{unit.id}"),
            key=lambda p: (p.stat().st_mtime if p.exists() else 0),
            reverse=True,
        )
        if hits:
            return hits[0]
    for cand in (Path("data/conductor") / unit.id, Path("data") / unit.id, Path(".") / unit.id):
        if cand.exists():
            return cand
    return Path("data/conductor") / unit.id


_ATTEMPT_SKIP = {"node_modules", "asset_manifest", "debug", "_stale_units", "repair", "__pycache__", ".oc"}
_ATTEMPT_EXT = {".ts", ".tsx", ".js", ".mjs", ".jsx", ".py", ".gd", ".tscn", ".json", ".html", ".css"}


def _snapshot_unit_files(unit, cap: int = 240_000) -> dict:
    """Text of the unit's source files right now (path -> content), for the patch-attempt log. Bounded, never raises."""
    out: dict = {}
    try:
        ud = _resolve_unit_dir(unit)
        if not ud or not ud.exists():
            return out
        total = 0
        for f in sorted(ud.rglob("*")):
            if not f.is_file() or f.suffix not in _ATTEMPT_EXT or any(x in _ATTEMPT_SKIP for x in f.relative_to(ud).parts):
                continue
            t = f.read_text(encoding="utf-8", errors="replace")
            if total + len(t) > cap or len(t) > 60_000:
                continue
            out[str(f.relative_to(ud))] = t
            total += len(t)
    except Exception:
        pass
    return out


def _log_patch_attempt(unit, level: int, attempt: int, failure_reason: str, before: dict, verdict_after: str) -> None:
    """Append one record per patch attempt to <project>/patch_attempts.jsonl: the files that failed, the verifier's error, the files after
    the patch and whether they then passed. Training data for repair/integration models (failed code -> error -> fix). Never raises."""
    try:
        import json as _json, time as _time
        ud = _resolve_unit_dir(unit)
        if not ud or not ud.exists():
            return
        after = _snapshot_unit_files(unit)
        changed = {k: v for k, v in after.items() if before.get(k) != v}
        with (ud.parent.parent / "patch_attempts.jsonl").open("a", encoding="utf-8") as fh:
            fh.write(_json.dumps({"ts": _time.time(), "unit": unit.id, "level": level, "attempt": attempt, "failure": str(failure_reason)[:6000],
                                  "before": before, "after_changed": changed, "verdict_after": verdict_after}, ensure_ascii=False) + "\n")
    except Exception:
        pass


def _attach_failing_sources(unit, failure_checks) -> str:
    """
    Embed the CURRENT on-disk content of files named in L1 failures.

    Patch prompts used to carry only error excerpts, so the model "fixed" an
    imagined version of the file and re-emitted fresh defects every round
    (observed live: a .tscn rewritten 3x that never gained its [gd_scene]
    header). Showing the real bytes — plus a format reference for Godot scene
    files — makes patch rounds converge instead of thrash.
    """
    import re as _re2
    try:
        ud = _resolve_unit_dir(unit)
        if not ud or not ud.exists():
            return ""
    except Exception:
        return ""

    names: list[str] = []
    for c in failure_checks:
        blob = f"{c.name}\n{c.stderr_excerpt or ''}\n{c.stdout_excerpt or ''}"
        for m in _re2.finditer(r"([\w\-./]+\.(?:gd|tscn|tres|py|tsx|ts|jsx|mjs|js))\b", blob):
            fn = m.group(1).lstrip("./")
            if fn not in names:
                names.append(fn)
        # "'x' imported from './hazards' but not exported there": the fix
        # needs the imported module's real exports, not just the importer.
        for m in _re2.finditer(r"imported from ['\"]\.{1,2}/([\w\-./]+)['\"]", blob):
            fn = m.group(1).split("/")[-1]
            if not _re2.search(r"\.\w+$", fn):
                fn += ".ts" if any(n.endswith(".ts") for n in names) else ".js"
            if fn not in names:
                names.append(fn)

    sections: list[str] = []
    for nm in names[:5]:
        stem = nm.split("/")[-1]
        hits = [p for p in ud.rglob(stem) if p.is_file()]
        if not hits:
            continue
        f = hits[0]
        try:
            body = f.read_text(encoding="utf-8", errors="replace")
        except Exception:
            continue
        chunk = body[:2200]
        ellipsis = "\n…(truncated)" if len(body) > 2200 else ""
        rel = f.relative_to(ud)
        sections.append(f"--- CURRENT CONTENT OF {rel} ---\n{chunk}{ellipsis}")

    has_tscn_failure = any(nm.endswith(".tscn") for nm in names)
    tscn_ref = (
        "\n\nGODOT .tscn FORMAT REFERENCE (a scene file MUST start with "
        "[gd_scene]; declare ext_resources before use; quote ids):\n"
        "[gd_scene load_steps=3 format=3]\n"
        "\n"
        "[ext_resource type=\"Script\" path=\"res://scripts/player.gd\" id=\"1\"]\n"
        "\n"
        "[sub_resource type=\"RectangleShape2D\" id=\"RectangleShape2D_1\"]\n"
        "size = Vector2(32, 48)\n"
        "\n"
        "[node name=\"Main\" type=\"Node2D\"]\n"
        "script = ExtResource(\"1\")\n"
        "\n"
        "[node name=\"Sprite\" type=\"Sprite2D\" parent=\".\"]\n"
        "position = Vector2(0, -16)\n"
        if has_tscn_failure else ""
    )
    if not sections and not tscn_ref:
        return ""
    src_block = ("\n\n".join(sections)) if sections else ""
    return f"\n\nCURRENT FILE CONTENTS (fix THESE bytes, do not reinvent):{tscn_ref}\n\n{src_block}"


class VerificationWiring:
    """
    Main wiring class that orchestrates the verification pipeline.
    """

    def __init__(self):
        self.verification_data_dir = Path("data/verification")
        self.verification_data_dir.mkdir(parents=True, exist_ok=True)

    def _get_verification_record_path(self, unit_id: str, input_hash: str,
                                      record_root: Optional[Path] = None) -> Path:
        """Get path for verification record"""
        root = record_root if record_root is not None else self.verification_data_dir
        return root / unit_id / f"{input_hash}.json"

    def _global_record_path(self, unit_id: str, input_hash: str) -> Path:
        """
        The DOCUMENTED canonical location: data/verification/<unit_id>/<hash>.json.
        Every record is mirrored here so operators (and the docs' grep checks)
        find evidence regardless of which namespaced store wrote it.
        """
        return Path("data") / "verification" / unit_id / f"{input_hash}.json"

    def _load_cached_record(self, unit_id: str, input_hash: str,
                            record_root: Optional[Path] = None) -> Optional[VerificationRecord]:
        """Load cached verification record if it exists (namespaced, then global mirror)."""
        for record_path in (
            self._get_verification_record_path(unit_id, input_hash, record_root),
            self._global_record_path(unit_id, input_hash),
        ):
            if record_path.exists():
                try:
                    with open(record_path, 'r') as f:
                        data = json.load(f)
                        # Convert dict to VerificationRecord
                        from conductor.verification_record import VerificationRecord, LevelResult, CheckResult
                        levels = {}
                        for level_num, level_data in data['levels'].items():
                            checks = [CheckResult(**check) for check in level_data['checks']]
                            levels[int(level_num)] = LevelResult(
                                level=int(level_data['level']),
                                verdict=level_data['verdict'],
                                checks=checks,
                                timestamp=level_data.get('timestamp', '')
                            )

                        return VerificationRecord(
                            unit_id=data['unit_id'],
                            input_hash=data['input_hash'],
                            levels=levels,
                            patch_rounds=data.get('patch_rounds', 0)
                        )
                except Exception:
                    continue
        return None

    def _save_verification_record(self, record: VerificationRecord,
                                  record_root: Optional[Path] = None):
        """Save verification record to disk (namespaced + documented global mirror)."""
        # Convert to dict for JSON serialization
        data = {
            'unit_id': record.unit_id,
            'input_hash': record.input_hash,
            'levels': {},
            'patch_rounds': record.patch_rounds
        }

        for level_num, level_result in record.levels.items():
            data['levels'][str(level_num)] = {
                'level': level_result.level,
                'verdict': level_result.verdict,
                'checks': [
                    {
                        'name': c.name,
                        'tool': c.tool,
                        'exit_code': c.exit_code,
                        'stdout_excerpt': c.stdout_excerpt,
                        'stderr_excerpt': c.stderr_excerpt,
                        'duration_ms': c.duration_ms
                    }
                    for c in level_result.checks
                ],
                'timestamp': level_result.timestamp
            }

        for record_path in (
            self._get_verification_record_path(record.unit_id, record.input_hash, record_root),
            self._global_record_path(record.unit_id, record.input_hash),
        ):
            try:
                record_path.parent.mkdir(parents=True, exist_ok=True)
                with open(record_path, 'w') as f:
                    json.dump(data, f, indent=2)
            except OSError:
                continue

    async def run_verification_pipeline(
        self,
        unit: Unit,
        tier: int,
        verify_l1: Callable[[Unit], LevelResult],
        verify_l2: Callable[[Unit], LevelResult],
        verify_l3: Callable[[Unit], LevelResult],
        verify_l4: Callable[[Unit], LevelResult],
        patch_builder: Callable[[Unit, str], None]
    ) -> bool:
        """
        Run the full verification pipeline for a unit.

        Returns True if unit reaches APPROVED state, False otherwise.
        """
        # Canonical unit-namespaced content hash — same key the L1/L2 writers use,
        # so the gate's cache probe finds exactly what they persisted.
        from conductor.verification_record import compute_input_hash
        input_hash = compute_input_hash(_resolve_unit_dir(unit), unit.id)

        # Check for cached record
        cached_record = self._load_cached_record(unit.id, input_hash)
        if cached_record is not None:
            # If the cached record is FAIL-grade or lacks required levels, treat it
            # as stale and re-verify rather than reusing (docker-era / legacy records
            # used to mask tooling errors as verdicts).
            stale = False
            for lvl in range(1, max(tier, 2) + 1):
                l = cached_record.levels.get(lvl)
                if l is None or l.verdict != "PASS":
                    stale = True
                    break
            if stale:
                print(f"🔄 Cache hit for unit {unit.id} but record is stale/failed — re-verifying fresh")
            else:
                print(f"🔄 Cache hit for unit {unit.id}, reusing verification record")
                try:
                    transition(unit, UnitState.APPROVED, record=cached_record, tier=tier)
                    return True
                except ValueError as e:
                    print(f"⚠️  Cached record doesn't meet tier requirements: {e}")

        # Initialize verification record
        record = VerificationRecord(
            unit_id=unit.id,
            input_hash=input_hash,
            levels={},
            patch_rounds=0
        )

        # Run L1 (always required)
        print(f"🔍 Running L1 verification for unit {unit.id}")
        l1_result = verify_l1(unit)
        record.levels[1] = l1_result

        # L1 failure routing with patch budget
        if l1_result.verdict == "FAIL":
            _handled = await self._handle_l1_failure(unit, record, patch_builder, verify_l1)
            # VerificationRecord -> adopt it: PASS (self-healed, continue to L2)
            #                        or FAIL (budget exhausted, surface evidence).
            # False/None -> no record recovered.
            if isinstance(_handled, VerificationRecord):
                if _handled.levels.get(1).verdict != "PASS":
                    return _handled
                record = _handled
            elif not _handled:
                return False

        # Run L2 (required for tier >= 1)
        if tier >= 1:
            print(f"🔍 Running L2 verification for unit {unit.id}")
            l2_result = verify_l2(unit)
            # Create new record with L2 result (VerificationRecord is frozen)
            new_levels = dict(record.levels)
            new_levels[2] = l2_result
            record = VerificationRecord(
                unit_id=record.unit_id,
                input_hash=record.input_hash,
                levels=new_levels,
                patch_rounds=record.patch_rounds
            )

            # L2 failure routing with patch budget
            if l2_result.verdict == "FAIL":
                _handled = await self._handle_l2_failure(unit, record, patch_builder, verify_l2)
                # VerificationRecord -> adopt it: PASS (self-healed) or FAIL
                #                        (budget exhausted, surface evidence).
                if isinstance(_handled, VerificationRecord):
                    if _handled.levels.get(2).verdict != "PASS":
                        return _handled
                    record = _handled
                elif not _handled:
                    return False

        # Save intermediate record (L1-L2 complete)
        self._save_verification_record(record)

        # L3 and L4 run AFTER Integrator merge (not per-unit)
        # This method only runs per-unit L1/L2 verification
        # Post-merge L3/L4 is handled by run_post_merge_verification()

        # Return the record for the caller to use
        return record

    async def _handle_l1_failure(        self,
        unit: Unit,
        record: VerificationRecord,
        patch_builder: Callable[[Unit, str], None],
        verify_l1: Callable[[Unit], LevelResult]
    ) -> VerificationRecord:
        """Handle L1 failure with patch attempts, returning the final record.

        Returns the record that reflects the FINAL state after the patch
        budget: on success this is the patched (PASS) record; on exhaustion it
        is the still-failing record persisted as evidence. Returning the record
        (instead of a bare bool) lets the caller adopt the patched state so a
        self-healed unit does not get hard-parked on the stale pre-patch FAIL.
        """
        budget = PATCH_BUDGETS[1]
        attempt = 0

        while attempt < budget:
            attempt += 1
            # Create new record with incremented patch rounds (VerificationRecord is frozen)
            record = VerificationRecord(
                unit_id=record.unit_id,
                input_hash=record.input_hash,
                levels=record.levels,
                patch_rounds=record.patch_rounds + 1
            )

            # Get the failure details
            failure_checks = [c for c in record.levels[1].checks if c.exit_code != 0]
            # BUG: this used to join c.stderr_excerpt ONLY. Most L1/L2 checks
            # (scene_flow, js_import_integrity, ...) put their actual failure
            # description in stdout_excerpt and leave stderr_excerpt as a
            # secondary/empty note — e.g. scene_flow's stdout carries
            # "Scene flow FAIL: BootScene.js:30 references unknown scene
            # 'StartScene'" (which key, which file, which line) while its
            # stderr just says "missing=Scenes not referenced in code: game,
            # game_over". Dropping stdout meant the patch LLM never saw which
            # key/file/line was wrong — only a vague "some scenes unreferenced"
            # note — so it patched blind for 3 rounds, once even inventing a
            # new file that made it worse (real case: menu_system/4f324c8e).
            failure_reason = "\n".join(
                f"{c.name}: {c.stdout_excerpt}" + (f" | {c.stderr_excerpt}" if c.stderr_excerpt else "")
                for c in failure_checks
            )
            failure_sources = _attach_failing_sources(unit, failure_checks)

            # Create patch prompt
            # If the failure is an unresolved import, the bug is a MISSING module:
            # the builder must EMIT a new file (in the correct subdirectory), not
            # just edit existing ones.
            fix_directive = (
                "IMPORTANT: A missing module means a file that does not exist yet. "
                "Create the new file(s) that satisfy the relative import — emit "
                "the full module. Emit EVERY file with its EXACT relative path "
                "from the unit root, preserving subdirectories — for example "
                "`systems/player/game_state.py`, NOT a bare `game_state.py`. If "
                "the project mixes languages (e.g. you only wrote "
                "game_state.js but controller.py imports .game_state), emit the "
                "matching <module>.py too, in the SAME subdirectory as the "
                "other modules.\n"
                if "reference_integrity" in failure_reason or "Unresolved import" in failure_reason
                else (
                    "IMPORTANT: an import names a symbol the target module does "
                    "not export. Make the names agree: either rename the import "
                    "to what the module actually exports (see its CURRENT CONTENT "
                    "above), or add the missing export to that module — and emit "
                    "BOTH files so the importer and the module stay in sync.\n"
                    if "not exported there" in failure_reason
                    else "Please fix the syntax/structure issues identified above.\n"
                )
            )
            patch_prompt = f"""
            L1 Verification Failed - Patch Required

            Unit: {unit.id}
            Failure Reason:
            {failure_reason}
            {failure_sources}

            {fix_directive}
            Return only the corrected code, no explanations.
            You MUST include at least one ``=== FILE:`` block in your reply —
            even for a non-code change — because a reply with zero FILE blocks
            is treated as a no-op and this attempt is wasted.
            """
            # Attempt counter makes the retry prompt NON-IDENTICAL every round
            # so the response cache does not replay attempt 1's (possibly
            # broken) reply. Without this, attempts 2/3 call the model with the
            # same bytes, hit llm_call's cache, and burn the budget re-reading
            # the same dead response.
            patch_prompt += f"\n(Patch attempt {attempt}/{budget}. Previous attempts returned no usable file blocks.)\n"

            print(f"🔧 Patch attempt {attempt}/{budget} for unit {unit.id} — L1 failure: "
                  f"{' '.join(str(failure_reason).split())[:400]}")

            # Apply patch
            _before = _snapshot_unit_files(unit)
            try:
                await patch_builder(unit, patch_prompt)
            except Exception as e:
                print(f"❌ Patch attempt {attempt} failed: {e}")
                continue

            # Re-run L1 verification using the provided function
            new_l1_result = await _maybe_await(verify_l1(unit))
            _log_patch_attempt(unit, 1, attempt, failure_reason, _before, str(getattr(new_l1_result, "verdict", "")))
            # Create new record with updated L1 result
            new_levels = dict(record.levels)
            new_levels[1] = new_l1_result
            record = VerificationRecord(
                unit_id=record.unit_id,
                input_hash=record.input_hash,
                levels=new_levels,
                patch_rounds=record.patch_rounds
            )

            if new_l1_result.verdict == "PASS":
                print(f"✅ Patch attempt {attempt} succeeded")
                self._save_verification_record(record)
                return record

        print(f"❌ Unit {unit.id} exhausted L1 patch budget ({budget} attempts)")
        # Persist the record with the final (still-failing) L1 result so the
        # gate sees real verification evidence instead of `no record`. Without
        # this, a legitimately-failing unit arrives at the gate with
        # verification_record=None, which the gate classifies as a HARD park
        # with no evidence and hard-blocks its entire DAG subtree. With the
        # record persisted, the gate's existing logic (l1 FAIL -> hard) applies
        # cleanly, and a pure patch-exhaustion-without-defect reads as soft.
        try:
            self._save_verification_record(record)
        except Exception as e:
            print(f"[conductor] ⚠️  could not persist exhausted-L1 record for {unit.id}: {e}")
        return record  # surface the FAIL record, not None

    async def _handle_l2_failure(
        self,
        unit: Unit,
        record: VerificationRecord,
        patch_builder: Callable[[Unit, str], None],
        verify_l2: Callable[[Unit], LevelResult]
    ) -> VerificationRecord:
        """Handle L2 failure with patch attempts, returning the final record.

        Mirrors ``_handle_l1_failure``: on patch success it returns the patched
        (PASS) record so the caller does not drop the healed state; on
        exhaustion it returns the persisted failing record as review evidence.
        """
        budget = PATCH_BUDGETS[2]
        attempt = 0

        while attempt < budget:
            attempt += 1
            # Create new record with incremented patch rounds (VerificationRecord is frozen)
            record = VerificationRecord(
                unit_id=record.unit_id,
                input_hash=record.input_hash,
                levels=record.levels,
                patch_rounds=record.patch_rounds + 1
            )

            # Get the failure details
            failure_checks = [c for c in record.levels[2].checks if c.exit_code != 0]
            # BUG: this used to join c.stderr_excerpt ONLY. Most L1/L2 checks
            # (scene_flow, js_import_integrity, ...) put their actual failure
            # description in stdout_excerpt and leave stderr_excerpt as a
            # secondary/empty note — e.g. scene_flow's stdout carries
            # "Scene flow FAIL: BootScene.js:30 references unknown scene
            # 'StartScene'" (which key, which file, which line) while its
            # stderr just says "missing=Scenes not referenced in code: game,
            # game_over". Dropping stdout meant the patch LLM never saw which
            # key/file/line was wrong — only a vague "some scenes unreferenced"
            # note — so it patched blind for 3 rounds, once even inventing a
            # new file that made it worse (real case: menu_system/4f324c8e).
            failure_reason = "\n".join(
                f"{c.name}: {c.stdout_excerpt}" + (f" | {c.stderr_excerpt}" if c.stderr_excerpt else "")
                for c in failure_checks
            )

            # Create patch prompt with test failure details
            patch_prompt = f"""
            L2 Verification Failed - Patch Required

            Unit: {unit.id}
            Test Failures:
            {failure_reason}

            Please fix the code to make the tests pass.
            Return only the corrected code, no explanations.
            """

            print(f"🔧 Patch attempt {attempt}/{budget} for unit {unit.id}")

            # Apply patch
            _before = _snapshot_unit_files(unit)
            try:
                await patch_builder(unit, patch_prompt)
            except Exception as e:
                print(f"❌ Patch attempt {attempt} failed: {e}")
                continue

            # Re-run L2 verification using the provided function
            new_l2_result = await _maybe_await(verify_l2(unit))
            _log_patch_attempt(unit, 2, attempt, failure_reason, _before, str(getattr(new_l2_result, "verdict", "")))
            # Create new record with updated L2 result
            new_levels = dict(record.levels)
            new_levels[2] = new_l2_result
            record = VerificationRecord(
                unit_id=record.unit_id,
                input_hash=record.input_hash,
                levels=new_levels,
                patch_rounds=record.patch_rounds
            )

            if new_l2_result.verdict == "PASS":
                print(f"✅ Patch attempt {attempt} succeeded")
                self._save_verification_record(record)
                return record

        print(f"❌ Unit {unit.id} exhausted L2 patch budget ({budget} attempts)")
        # Persist the final (still-failing) record so the gate has real L2
        # evidence instead of `no record` -> hard park with nothing to review.
        try:
            self._save_verification_record(record)
        except Exception as e:
            print(f"[conductor] ⚠️  could not persist exhausted-L2 record for {unit.id}: {e}")
        return record  # surface the FAIL record, not None

    async def run_post_merge_verification(
        self,
        merged_service: Dict,
        tier: int,
        verify_l3: Callable,
        verify_l4: Callable
    ) -> bool:
        """
        Run L3 and L4 verification on merged output.
        This runs after the Integrator merge step.
        """
        print(f"🔍 Running post-merge verification for tier {tier}")

        # L3 verification (boot tests, cross-service probes)
        if tier >= 2:
            print(f"🔍 Running L3 verification")
            l3_result = verify_l3(merged_service)

            if l3_result.verdict == "FAIL":
                print(f"❌ L3 verification failed: {l3_result}")
                # L3 failures route back to owning units, not auto-patched
                return False

        # L4 verification (semantic, quorum-voted)
        if tier >= 3:
            print(f"🔍 Running L4 verification")
            l4_result = verify_l4(merged_service)

            if l4_result.verdict == "FAIL":
                print(f"❌ L4 verification failed (hard gate for tier {tier})")
                return False
            elif l4_result.verdict == "ADVISORY_FAIL":
                print(f"⚠️  L4 verification advisory fail (soft gate for tier {tier})")
                # For tier 3+, this would block approval
                if tier >= 3:
                    return False

        return True


    async def run_verification_pipeline_with_record(
        self,
        unit: Unit,
        tier: int,
        verify_l1: Callable,
        verify_l2: Callable,
        verify_l3: Callable,
        verify_l4: Callable,
        patch_builder: Callable,
        unit_dir: Path,
        workspace_root: Optional[Path] = None,
        project_id: str = "",
    ) -> Optional[VerificationRecord]:
        """
        Run the full verification pipeline for a unit and return the VerificationRecord.

        This runs L1 and L2 per-unit (with patch budgets), saves the record,
        and returns it. L3 and L4 run post-merge via run_post_merge_verification().

        `workspace_root` + `project_id` namespace the verification-record cache:
        two projects that produce byte-identical unit trees must NOT reuse each
        other's records (a stale FAILED record from a prior build of the same
        content would otherwise masquerade as verification evidence). The cache
        directory also moves under the workspace so parallel independent builds
        can't clobber a shared global `data/verification`.
        """
        # Canonical unit-namespaced content hash — same key the L1/L2 writers use,
        # so the gate's cache probe finds exactly what they persisted.
        from conductor.verification_record import compute_input_hash
        input_hash = compute_input_hash(_resolve_unit_dir(unit), unit.id, project_id)
        # Namespace the record store per workspace/project so identical content
        # from different build jobs never collides on the same record file.
        # NOTE: this is a LOCAL variable, not self.verification_data_dir — the
        # wiring is a process-wide singleton and parallel units mutating shared
        # state misrouted each other's records. The old code also appended
        # unit.id here while _get_verification_record_path appends it again,
        # producing doubled <unit>/<unit>/ directories.
        record_root: Optional[Path] = None
        if workspace_root is not None:
            record_root = Path(workspace_root) / "verification" / (project_id or "p_unknown")
            record_root.mkdir(parents=True, exist_ok=True)

        # Check for cached record
        cached_record = self._load_cached_record(unit.id, input_hash, record_root)
        l1_fresh = None
        if cached_record is not None:
            print(f"🔄 Cache hit for unit {unit.id}, reusing verification record")
            if cached_record.meets_tier(tier):
                # L1 is deterministic and cheap, and a record written under an older, laxer L1 still says PASS for the same bytes
                # (bf8346a1 economy_engine: a missing named export was approved from a day-old record and failed the merge). Trust the
                # cache only when L1 still passes today.
                l1_fresh = await _maybe_await(verify_l1(unit))
                if l1_fresh.verdict != "FAIL":
                    return cached_record
                print(f"🔄 Cached record for unit {unit.id} fails L1 today — discarding it and re-verifying")

        # Initialize verification record
        record = VerificationRecord(
            unit_id=unit.id,
            input_hash=input_hash,
            levels={},
            patch_rounds=0
        )

        # Run L1 (always required)
        print(f"🔍 Running L1 verification for unit {unit.id}")
        l1_result = l1_fresh if l1_fresh is not None else await _maybe_await(verify_l1(unit))
        record.levels[1] = l1_result

        # L1 failure routing with patch budget
        if l1_result.verdict == "FAIL":
            _handled = await self._handle_l1_failure(unit, record, patch_builder, verify_l1)
            if isinstance(_handled, VerificationRecord):
                # Patch success OR budget exhaustion: adopt the healed/real record
                # so the gate sees PASS (self-healed) instead of the stale FAIL.
                if _handled.levels.get(1).verdict != "PASS":
                    return _handled  # budget exhausted — surface FAIL evidence
                record = _handled
            elif not _handled:
                self._save_verification_record(record, record_root)
                return None

        # Run L2 (required for tier >= 1)
        if tier >= 1:
            print(f"🔍 Running L2 verification for unit {unit.id}")
            l2_result = await _maybe_await(verify_l2(unit))
            # A skipped L2 (artifact-only unit, no test file, or infra unavailable
            # to run the sandbox) is a COVERAGE GAP, not a defect — record it as
            # an advisory so the gate never crashes or hard-parks on "None".
            if l2_result is None or (not getattr(l2_result, "levels", None)):
                from conductor.verification_record import LevelResult, CheckResult
                l2_result = VerificationRecord(
                    unit_id=unit.id,
                    input_hash=record.input_hash,
                    levels={
                        2: LevelResult(level=2, verdict="ADVISORY_FAIL", checks=[CheckResult(
                            name="test_file_exists", tool="verify_l2", exit_code=1,
                            stdout_excerpt="L2 skipped (artifact-only unit or no sandbox)",
                            stderr_excerpt="No runnable test produced for this unit.",
                            duration_ms=0,
                        )])
                    },
                    patch_rounds=0,
                )
            # Create new record with L2 result
            new_levels = dict(record.levels)
            new_levels[2] = l2_result.levels.get(2) or l2_result
            record = VerificationRecord(
                unit_id=record.unit_id,
                input_hash=record.input_hash,
                levels=new_levels,
                patch_rounds=record.patch_rounds
            )

            l2_level = new_levels[2]
            # L2 failure routing with patch budget
            if getattr(l2_level, "verdict", None) == "FAIL":
                _handled = await self._handle_l2_failure(unit, record, patch_builder, verify_l2)
                if isinstance(_handled, VerificationRecord):
                    if _handled.levels.get(2).verdict != "PASS":
                        return _handled  # budget exhausted — surface FAIL evidence
                    # Patch success: adopt the healed record so the gate sees the
                    # post-heal PASS (not the stale pre-patch FAIL), then save.
                    record = _handled
                    self._save_verification_record(record, record_root)
                elif not _handled:
                    self._save_verification_record(record, record_root)
                    return None

        # Save record (L1-L2 complete) — namespaced + global mirror
        self._save_verification_record(record, record_root)
        return record

def get_wiring() -> VerificationWiring:
    """Get the global verification wiring instance"""
    global _global_wiring
    if _global_wiring is None:
        _global_wiring = VerificationWiring()
    return _global_wiring


# Global instance
_global_wiring = None
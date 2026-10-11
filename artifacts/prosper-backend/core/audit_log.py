"""
Audit Log — Phase 7: Security
================================
Unified immutable append-only audit trail for all capability-gated actions.
Records: ts, session_id, capability, route, ip, outcome, trace_id.
File mode 0600. Also publishes ADMIN/EXECUTE events to the event bus.
"""
from __future__ import annotations
import json
import os
from core.paths import DATA_ROOT
import time
from pathlib import Path
from threading import Lock
from typing import Optional

_LOG_PATH = Path(
    os.getenv("PROSPER_AUDIT_LOG_PATH") or
    os.path.join(os.getenv("PROSPER_WORKSPACE_DIR", DATA_ROOT), "audit.jsonl")
)
_MAX_ENTRIES = int(os.getenv("PROSPER_AUDIT_MAX_ENTRIES", "50000"))
_LOCK = Lock()

_HIGH_CAPS = {"EXECUTE_CODE", "ADMIN", "MANAGE_WORKERS"}


def record(
    *,
    ip: str,
    method: str,
    path: str,
    status: int,
    duration_ms: float = 0,
    capability: Optional[str] = None,
    session_hint: str = "",
    trace_id: Optional[str] = None,
    outcome: str = "ok",
) -> None:
    entry = {
        "ts":          time.time(),
        "ip":          ip,
        "method":      method,
        "path":        path,
        "status":      status,
        "duration_ms": round(duration_ms, 1),
        "capability":  capability,
        "session":     session_hint[:8] if session_hint else "",  # hash prefix only
        "trace_id":    trace_id,
        "outcome":     outcome,
    }
    _write(entry)

    # Publish high-privilege events to event bus (async-safe fire-and-forget)
    if capability in _HIGH_CAPS:
        try:
            from core.event_bus import publish_sync
            publish_sync("audit." + (capability or "unknown").lower(), **entry)
        except Exception:
            pass


def _write(entry: dict) -> None:
    try:
        _LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
        line = json.dumps(entry, default=str) + "\n"
        fd = os.open(str(_LOG_PATH), os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o600)
        try:
            os.write(fd, line.encode("utf-8"))
        finally:
            os.close(fd)
    except Exception:
        pass


def tail(limit: int = 100, capability_filter: Optional[str] = None) -> list[dict]:
    try:
        if not _LOG_PATH.exists():
            return []
        lines = _LOG_PATH.read_text(encoding="utf-8").splitlines()
        entries = []
        for line in reversed(lines):
            if not line.strip():
                continue
            try:
                e = json.loads(line)
                if capability_filter and e.get("capability") != capability_filter:
                    continue
                entries.append(e)
                if len(entries) >= limit:
                    break
            except Exception:
                continue
        return entries
    except Exception:
        return []

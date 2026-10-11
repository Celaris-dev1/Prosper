"""
Tracer — Phase 4: Observability
================================
Lightweight distributed tracer. Writes spans to traces.jsonl.
Compatible with OpenTelemetry wire format for future Jaeger export.
No external dependencies.
"""
from __future__ import annotations
import json
import os
from core.paths import DATA_ROOT
import time
import uuid
from contextlib import contextmanager
from pathlib import Path
from threading import Lock
from typing import Any, Optional

_DATA_DIR   = Path(os.getenv("PROSPER_WORKSPACE_DIR", DATA_ROOT))
_TRACE_FILE = _DATA_DIR / "traces.jsonl"
_MAX_SPANS  = int(os.getenv("PROSPER_TRACE_MAX_SPANS", "50000"))
_RETENTION_H = float(os.getenv("PROSPER_TRACE_RETENTION_HOURS", "24"))

_lock   = Lock()
_spans: list[dict] = []   # in-memory ring buffer
_span_count = 0


def new_trace_id() -> str:
    return uuid.uuid4().hex


def start_span(
    name: str,
    trace_id: Optional[str] = None,
    parent_id: Optional[str] = None,
    service: str = "orchestrator",
    **attrs: Any,
) -> str:
    span_id = uuid.uuid4().hex[:16]
    span = {
        "span_id":   span_id,
        "trace_id":  trace_id or new_trace_id(),
        "parent_id": parent_id,
        "name":      name,
        "service":   service,
        "started_at": time.time(),
        "ended_at":   None,
        "status":     "running",
        "attrs":      attrs,
    }
    global _span_count
    with _lock:
        _spans.append(span)
        _span_count += 1
        if len(_spans) > _MAX_SPANS:
            _spans.pop(0)
    return span_id


def end_span(span_id: str, status: str = "ok", **attrs: Any) -> None:
    now = time.time()
    with _lock:
        for sp in reversed(_spans):
            if sp["span_id"] == span_id:
                sp["ended_at"] = now
                sp["status"]   = status
                sp["duration_ms"] = round((now - sp["started_at"]) * 1000, 1)
                sp["attrs"].update(attrs)
                _flush_span(sp)
                return


def _flush_span(span: dict) -> None:
    try:
        _DATA_DIR.mkdir(parents=True, exist_ok=True)
        line = json.dumps(span, default=str) + "\n"
        with open(_TRACE_FILE, "a", encoding="utf-8") as f:
            f.write(line)
    except Exception:
        pass


@contextmanager
def span(name: str, trace_id: Optional[str] = None, parent_id: Optional[str] = None, **attrs):
    """Context manager for automatic span lifecycle."""
    sid = start_span(name, trace_id=trace_id, parent_id=parent_id, **attrs)
    try:
        yield sid
        end_span(sid, status="ok")
    except Exception as exc:
        end_span(sid, status="error", error=str(exc))
        raise


def get_trace(trace_id: str) -> list[dict]:
    with _lock:
        return [s for s in _spans if s.get("trace_id") == trace_id]


def recent_spans(limit: int = 200, service: Optional[str] = None, status: Optional[str] = None) -> list[dict]:
    with _lock:
        results = list(reversed(_spans))
    if service:
        results = [s for s in results if s.get("service") == service]
    if status:
        results = [s for s in results if s.get("status") == status]
    return results[:limit]


def stats() -> dict:
    with _lock:
        total = len(_spans)
        running = sum(1 for s in _spans if s.get("status") == "running")
    cutoff = time.time() - _RETENTION_H * 3600
    return {
        "total_in_buffer": total,
        "running_spans": running,
        "max_buffer": _MAX_SPANS,
        "retention_hours": _RETENTION_H,
    }

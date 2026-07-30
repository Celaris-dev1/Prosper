"""
Event Bus — Phase 4: Observability
====================================
Internal publish/subscribe bus for all major system events.
Replaces scattered print() calls. SSE endpoints subscribe here.

Standard event kinds:
  task.started  task.completed  task.failed  task.stuck
  crystal.created  crystal.rejected  contradiction.detected
  budget.warning  budget.exceeded
  worker.offline  worker.recovered
  mission.started  mission.failed  mission.rollback
  memory.evicted  memory.contradiction
"""
from __future__ import annotations
import asyncio
import fnmatch
import json
import time
import uuid
from collections import deque
from typing import Any, Callable, Optional

_MAX_HISTORY = 500
_history: deque[dict] = deque(maxlen=_MAX_HISTORY)
_subscribers: list[tuple[str, asyncio.Queue]] = []   # (pattern, queue)
_lock = asyncio.Lock()


async def publish(kind: str, **payload: Any) -> None:
    event = {
        "id":      uuid.uuid4().hex[:12],
        "kind":    kind,
        "ts":      time.time(),
        "payload": payload,
    }
    async with _lock:
        _history.append(event)
        for i, (pat, q) in enumerate(_subscribers):
            if fnmatch.fnmatch(kind, pat):
                try:
                    q.put_nowait(event)
                except asyncio.QueueFull:
                    # Skip this subscriber for this event to avoid blocking.
                    # Optionally, log a warning here.
                    pass


def publish_sync(kind: str, **payload: Any) -> None:
    """Thread-safe fire-and-forget publish from synchronous code."""
    try:
        # Try to get the current running loop
        loop = asyncio.get_running_loop()
    except RuntimeError:
        loop = None

    if loop and loop.is_running():
        # We are inside a running event loop, schedule the coroutine as a task.
        try:
            loop.create_task(publish(kind, **payload))
        except Exception:
            # If we cannot create the task, ignore the error to avoid breaking the sync caller.
            pass
    else:
        # No running loop, we run the coroutine and block until completion.
        try:
            asyncio.run(publish(kind, **payload))
        except Exception:
            # If we cannot run the coroutine, ignore the error.
            pass


def subscribe(pattern: str = "*", maxsize: int = 200) -> asyncio.Queue:
    q: asyncio.Queue = asyncio.Queue(maxsize=maxsize)
    _subscribers.append((pattern, q))
    return q


def unsubscribe(q: asyncio.Queue) -> None:
    global _subscribers
    _subscribers = [(p, sq) for p, sq in _subscribers if sq is not q]


def recent(limit: int = 50, kind_filter: Optional[str] = None) -> list[dict]:
    events = list(_history)
    if kind_filter:
        events = [e for e in events if fnmatch.fnmatch(e["kind"], kind_filter)]
    return list(reversed(events))[-limit:]


def stats() -> dict:
    return {
        "history_size": len(_history),
        "active_subscribers": len(_subscribers),
        "max_history": _MAX_HISTORY,
    }

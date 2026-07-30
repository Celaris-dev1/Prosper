"""
LearnScheduler (v2 — T2-D upgrade) — recurring, never-forget learning loop.

Upgrade T2-D: Priority queue + urgency decay + add_topic() for auto-learn.

  Problems:  Topics were flat strings with no priority. Scheduler ran the
             oldest-due item regardless of importance. No API existed for
             the /remember route to enqueue a knowledge-gap research task.

  Fixes:
    - Each schedule now carries a ``priority`` (1-10) and an ``urgency_score``
      that decays upward as time passes (urgency = priority × (1 + age_hours/24)).
    - The tick selects the highest urgency_score item when multiple are due,
      so critical topics always run before low-importance ones.
    - add_topic(topic, priority, tags, due_in_minutes, meta) is a lightweight
      one-shot enqueue used by the T2-E auto-learn trigger in /remember.
      One-shot topics run once then are removed (no interval_seconds required).
    - Semantic dedup: when a new topic is added, its string is compared against
      existing pending topics via simple token-overlap. If overlap > 0.6, the
      new topic is merged (priority is max of both) instead of duplicated.
"""
from __future__ import annotations

import asyncio
import json
import os
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Awaitable, Callable, Optional


TICK_SECONDS         = 30
HISTORY_PER_SCHEDULE = 25
DEFAULT_INTERVAL_SEC = 7 * 24 * 60 * 60
MIN_INTERVAL_SEC     = 5 * 60
URGENCY_DECAY_HOURS  = 24.0   # urgency doubles every N hours of wait


def _utcnow_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _token_overlap(a: str, b: str) -> float:
    """Jaccard token overlap for simple semantic dedup."""
    ta = set(a.lower().split())
    tb = set(b.lower().split())
    if not ta or not tb:
        return 0.0
    return len(ta & tb) / len(ta | tb)


def _urgency(sched: dict, now: float) -> float:
    """Compute current urgency score for a schedule entry."""
    priority  = float(sched.get("priority", 5))
    next_run  = sched.get("next_run_at", now)
    wait_hrs  = max(0.0, (now - next_run) / 3600.0)
    decay     = 1.0 + wait_hrs / URGENCY_DECAY_HOURS
    return priority * decay


class LearnScheduler:
    """
    Drives recurring and one-shot /learn runs with priority ordering.
    """

    def __init__(
        self,
        root: str | os.PathLike,
        run_callback: Callable[[dict], Awaitable[dict]],
    ):
        self.root         = Path(root)
        self.root.mkdir(parents=True, exist_ok=True)
        self.path         = self.root / "schedules.json"
        self.run_callback = run_callback
        self._lock        = asyncio.Lock()
        self._task: Optional[asyncio.Task]  = None
        self._stop_evt    = asyncio.Event()
        self._schedules: list[dict]         = self._load()

    # ── disk I/O ──────────────────────────────────────────
    def _load(self) -> list[dict]:
        if not self.path.exists():
            return []
        try:
            data = json.loads(self.path.read_text())
            if isinstance(data, list):
                return data
            return data.get("schedules", []) or []
        except Exception as e:
            print(f"⚠️  LearnScheduler: corrupt {self.path}, ignoring: {e}")
            try:
                self.path.rename(self.path.with_suffix(".json.corrupt"))
            except Exception:
                pass
            return []

    def _persist_unlocked(self) -> None:
        tmp = self.path.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(self._schedules, indent=2, sort_keys=True))
        os.replace(tmp, self.path)

    async def _persist(self) -> None:
        await asyncio.to_thread(self._persist_unlocked)

    # ── public API ────────────────────────────────────────
    async def list(self) -> list[dict]:
        async with self._lock:
            return [self._public_view(s) for s in self._schedules]

    async def get(self, sched_id: str) -> Optional[dict]:
        async with self._lock:
            for s in self._schedules:
                if s["id"] == sched_id:
                    return self._public_view(s)
        return None

    async def add(
        self,
        *,
        topic: str,
        interval_seconds: int,
        request: dict,
        start_immediately: bool = True,
        priority: int = 5,
    ) -> dict:
        if interval_seconds < MIN_INTERVAL_SEC:
            raise ValueError(f"interval_seconds must be ≥ {MIN_INTERVAL_SEC}")
        sched = {
            "id":               uuid.uuid4().hex[:8],
            "topic":            topic,
            "interval_seconds": int(interval_seconds),
            "priority":         max(1, min(10, int(priority))),
            "one_shot":         False,
            "enabled":          True,
            "request":          request,
            "next_run_at":      time.time() if start_immediately else time.time() + interval_seconds,
            "last_run_at":      None,
            "last_status":      None,
            "last_error":       None,
            "created_at":       _utcnow_iso(),
            "history":          [],
        }
        async with self._lock:
            self._schedules = [s for s in self._schedules if s["topic"] != topic]
            self._schedules.append(sched)
            await self._persist()
        return self._public_view(sched)

    async def add_topic(
        self,
        topic: str,
        *,
        priority: int = 7,
        tags: list[str] | None = None,
        due_in_minutes: int = 3,
        meta: dict | None = None,
    ) -> dict:
        """
        T2-D: Lightweight one-shot enqueue, used by /remember auto-learn (T2-E).

        Runs once at ``due_in_minutes`` in the future, then is removed.
        Semantically deduplicates against existing pending one-shot topics:
        if token-overlap > 0.6 with an existing pending topic, the new topic
        is merged (priority raised to max of both) instead of duplicated.
        """
        async with self._lock:
            now = time.time()
            # Semantic dedup: merge with similar pending one-shots
            for s in self._schedules:
                if not s.get("one_shot"):
                    continue
                if s.get("last_run_at") is not None:
                    continue  # already ran
                if _token_overlap(topic, s["topic"]) > 0.6:
                    s["priority"] = max(s.get("priority", 5), priority)
                    s["next_run_at"] = min(
                        s.get("next_run_at", now),
                        now + due_in_minutes * 60,
                    )
                    await self._persist()
                    print(
                        f"🔀 LearnScheduler: merged '{topic}' into "
                        f"existing one-shot '{s['topic']}' (priority={s['priority']})"
                    )
                    return self._public_view(s)

            sched = {
                "id":               uuid.uuid4().hex[:8],
                "topic":            topic,
                "interval_seconds": 0,
                "priority":         max(1, min(10, int(priority))),
                "one_shot":         True,
                "enabled":          True,
                "request":          {
                    "topic": topic,
                    "tags":  tags or [],
                    **(meta or {}),
                },
                "next_run_at":  now + due_in_minutes * 60,
                "last_run_at":  None,
                "last_status":  None,
                "last_error":   None,
                "created_at":   _utcnow_iso(),
                "history":      [],
            }
            self._schedules.append(sched)
            await self._persist()
            print(
                f"📚 LearnScheduler: one-shot queued '{topic}' "
                f"(priority={priority}, due in {due_in_minutes}m)"
            )
        return self._public_view(sched)

    async def remove(self, sched_id: str) -> bool:
        async with self._lock:
            before = len(self._schedules)
            self._schedules = [s for s in self._schedules if s["id"] != sched_id]
            if len(self._schedules) == before:
                return False
            await self._persist()
        return True

    async def set_enabled(self, sched_id: str, enabled: bool) -> Optional[dict]:
        async with self._lock:
            for s in self._schedules:
                if s["id"] == sched_id:
                    s["enabled"] = bool(enabled)
                    if enabled and s["next_run_at"] < time.time():
                        s["next_run_at"] = time.time()
                    await self._persist()
                    return self._public_view(s)
        return None

    async def trigger(self, sched_id: str) -> Optional[dict]:
        async with self._lock:
            for s in self._schedules:
                if s["id"] == sched_id:
                    s["next_run_at"] = time.time()
                    await self._persist()
                    return self._public_view(s)
        return None

    # ── lifecycle ─────────────────────────────────────────
    def start(self) -> None:
        if self._task and not self._task.done():
            return
        self._stop_evt.clear()
        self._task = asyncio.create_task(self._run_loop(), name="learn-scheduler")
        print(f"🕒 LearnScheduler started — {len(self._schedules)} schedule(s) on disk.")

    async def stop(self) -> None:
        self._stop_evt.set()
        if self._task:
            try:
                await asyncio.wait_for(self._task, timeout=10)
            except asyncio.TimeoutError:
                self._task.cancel()
            self._task = None

    # ── internals ─────────────────────────────────────────
    async def _run_loop(self) -> None:
        while not self._stop_evt.is_set():
            try:
                await self._tick()
            except Exception as e:
                print(f"⚠️  LearnScheduler tick failed: {e}")
            try:
                await asyncio.wait_for(self._stop_evt.wait(), timeout=TICK_SECONDS)
            except asyncio.TimeoutError:
                pass

    async def _tick(self) -> None:
        now = time.time()
        async with self._lock:
            due = [
                s for s in self._schedules
                if s.get("enabled") and s.get("next_run_at", 0) <= now
            ]
        if not due:
            return
        # T2-D: run highest-urgency item first
        due.sort(key=lambda s: _urgency(s, now), reverse=True)
        for s in due:
            await self._execute(s)

    async def _execute(self, sched: dict) -> None:
        started = time.time()
        request = dict(sched.get("request") or {})
        request.setdefault("topic", sched["topic"])
        try:
            result = await self.run_callback(request)
            status = result.get("status", "UNKNOWN")
            entry  = {
                "ts":       _utcnow_iso(),
                "status":   status,
                "pages":    result.get("pages", 0),
                "crystals": result.get("crystals", 0),
                "elapsed":  round(time.time() - started, 2),
            }
            err = None
        except Exception as e:
            status = "ERROR"
            entry  = {
                "ts":      _utcnow_iso(),
                "status":  status,
                "elapsed": round(time.time() - started, 2),
                "error":   str(e)[:500],
            }
            err = str(e)[:500]
            print(f"⚠️  Scheduled learn for topic={sched['topic']} failed: {e}")

        async with self._lock:
            if sched.get("one_shot"):
                self._schedules = [s for s in self._schedules if s["id"] != sched["id"]]
            else:
                for s in self._schedules:
                    if s["id"] == sched["id"]:
                        s["last_run_at"] = started
                        s["last_status"] = status
                        s["last_error"]  = err
                        s["next_run_at"] = started + s["interval_seconds"]
                        history = s.get("history") or []
                        history.append(entry)
                        s["history"] = history[-HISTORY_PER_SCHEDULE:]
                        break
            await self._persist()

    @staticmethod
    def _public_view(s: dict) -> dict:
        return {
            "id":               s["id"],
            "topic":            s["topic"],
            "interval_seconds": s.get("interval_seconds", 0),
            "priority":         s.get("priority", 5),
            "one_shot":         s.get("one_shot", False),
            "enabled":          s.get("enabled", True),
            "next_run_at":      s.get("next_run_at"),
            "last_run_at":      s.get("last_run_at"),
            "last_status":      s.get("last_status"),
            "last_error":       s.get("last_error"),
            "created_at":       s.get("created_at"),
            "request_summary": {
                "seeds":     (s.get("request") or {}).get("seeds"),
                "query":     (s.get("request") or {}).get("query"),
                "max_pages": (s.get("request") or {}).get("max_pages"),
                "max_depth": (s.get("request") or {}).get("max_depth"),
            },
            "history": s.get("history", []),
        }

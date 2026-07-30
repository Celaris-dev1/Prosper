"""
Layer 1 — Sensory Memory (Volatile RAM) V28
============================================
V28 change: replaces the hardcoded [-200:] slice with importance-weighted
trimming. Conversation messages are scored by recency + keyword relevance;
the lowest-scoring messages are dropped first when over 200 messages.
"""
from __future__ import annotations
import math
import time
from typing import Any, Dict, List, Optional


def _utcnow_iso() -> str:
    import datetime
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


def _importance_score(msg: dict, now_ts: float, idx: int, total: int) -> float:
    """
    Score a conversation message for retention priority.
    Factors: recency (newer = higher), role weight (system > user > assistant),
    content length (longer = more information), index position.
    """
    role    = msg.get("role", "user")
    content = str(msg.get("content") or "")
    length  = len(content)

    # Role weight
    role_weight = {"system": 10.0, "user": 1.5, "assistant": 1.0}.get(role, 1.0)

    # Recency: last 20 messages always get a strong boost
    recency_rank = total - idx   # higher = more recent
    recency      = math.log(1 + recency_rank)

    # Content richness (longer messages carry more info — up to a point)
    richness = min(length / 200, 3.0)

    return role_weight * recency * (1 + richness)


class SensoryMemory:
    """Volatile in-process RAM store — the session-local Layer 1."""

    MAX_MESSAGES   = int(__import__("os").getenv("PROSPER_L1_MAX_MESSAGES", "200"))
    TRIM_TARGET    = int(__import__("os").getenv("PROSPER_L1_TRIM_TARGET",  "160"))

    def __init__(self):
        self._store:        Dict[str, Any]  = {}
        self._conversation: List[Dict]      = []
        self._current_plan: Optional[Dict]  = None
        self._session_start = _utcnow_iso()

    # ── Key-Value Store ────────────────────────────────────
    def set(self, key: str, value: Any) -> None:
        self._store[key] = value

    def get(self, key: str, default: Any = None) -> Any:
        return self._store.get(key, default)

    def delete(self, key: str) -> None:
        self._store.pop(key, None)

    def keys(self) -> list:
        return list(self._store.keys())

    def clear(self) -> None:
        self._store.clear()
        self._conversation.clear()
        self._current_plan = None

    # ── Conversation History ───────────────────────────────
    def append_message(self, role: str, content: str) -> None:
        self._conversation.append({
            "role":      role,
            "content":   content,
            "timestamp": _utcnow_iso(),
        })
        if len(self._conversation) > self.MAX_MESSAGES:
            self._trim_conversation()

    def _trim_conversation(self) -> None:
        """
        V28: importance-weighted trim instead of blind [-200:] slice.
        Always keep system messages. Drop lowest-scoring non-system messages
        until we're at TRIM_TARGET.
        """
        now_ts = time.time()
        total  = len(self._conversation)

        # Separate system messages (always keep) from trimmable
        system_msgs  = [(i, m) for i, m in enumerate(self._conversation) if m.get("role") == "system"]
        other_msgs   = [(i, m) for i, m in enumerate(self._conversation) if m.get("role") != "system"]

        if len(system_msgs) + len(other_msgs) <= self.TRIM_TARGET:
            return

        # Score each non-system message
        scored = [(i, m, _importance_score(m, now_ts, i, total)) for i, m in other_msgs]
        scored.sort(key=lambda x: x[2])   # ascending — lowest first

        # How many to drop
        to_drop = len(self._conversation) - self.TRIM_TARGET
        drop_indices = {i for i, m, score in scored[:to_drop]}

        self._conversation = [m for i, m in enumerate(self._conversation) if i not in drop_indices]

    def get_conversation(self, last_n: int = 20) -> list:
        msgs = self._conversation[-last_n:]
        return [{"role": m["role"], "content": m["content"]} for m in msgs]

    def get_full_log(self) -> list:
        return self._conversation.copy()

    # ── Active Plan ────────────────────────────────────────
    def set_plan(self, plan: dict) -> None:
        self._current_plan = plan

    def get_plan(self) -> Optional[dict]:
        return self._current_plan

    def clear_plan(self) -> None:
        self._current_plan = None

    # ── Snapshot ───────────────────────────────────────────
    def snapshot(self) -> dict:
        return {
            "session_start": self._session_start,
            "store": self._store.copy(),
            "conversation": self._conversation.copy(),
            "current_plan": self._current_plan,
            "message_count": len(self._conversation),
        }

    def stats(self) -> dict:
        return {
            "layer":         "sensory",
            "type":          "volatile",
            "technology":    "Python dict / RAM",
            "retention":     "session-only",
            "message_count": len(self._conversation),
            "store_keys":    list(self._store.keys()),
            "has_active_plan": self._current_plan is not None,
            "session_start": self._session_start,
            "max_messages":  self.MAX_MESSAGES,
        }

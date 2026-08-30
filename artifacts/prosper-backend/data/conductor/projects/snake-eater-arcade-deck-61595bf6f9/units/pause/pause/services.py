"""Core pause state management service."""

import threading
import time
from datetime import datetime, timezone
from typing import Dict, Optional
from uuid import UUID

from .models import PauseResponse, PauseStatus


class PauseService:
    """In-memory pause state manager for game sessions."""

    def __init__(self) -> None:
        self._lock = threading.RLock()
        self._states: Dict[UUID, Dict] = {}

    def pause(self, session_id: UUID) -> PauseResponse:
        """Pause a session. Returns the updated state."""
        with self._lock:
            now = datetime.now(timezone.utc)
            state = self._states.get(session_id)
            if state is None:
                state = {
                    "paused": False,
                    "paused_at": None,
                    "resumed_at": None,
                    "accumulated_pause": 0.0,
                }
                self._states[session_id] = state

            if not state["paused"]:
                state["paused"] = True
                state["paused_at"] = now
                state["resumed_at"] = None
            # If already paused, keep original paused_at
            return PauseResponse(
                session_id=session_id,
                paused=state["paused"],
                paused_at=state["paused_at"],
                resumed_at=state["resumed_at"],
            )

    def resume(self, session_id: UUID) -> PauseResponse:
        """Resume a paused session. Returns the updated state."""
        with self._lock:
            state = self._states.get(session_id)
            if state is None:
                raise KeyError(f"Session {session_id} not found")

            if state["paused"]:
                now = datetime.now(timezone.utc)
                # Accumulate pause duration
                if state["paused_at"] is not None:
                    delta = (now - state["paused_at"]).total_seconds()
                    state["accumulated_pause"] += delta
                state["paused"] = False
                state["resumed_at"] = now
                state["paused_at"] = None
            return PauseResponse(
                session_id=session_id,
                paused=state["paused"],
                paused_at=state["paused_at"],
                resumed_at=state["resumed_at"],
            )

    def get_status(self, session_id: UUID) -> PauseStatus:
        """Get the current pause status for a session."""
        with self._lock:
            state = self._states.get(session_id)
            if state is None:
                raise KeyError(f"Session {session_id} not found")

            # If currently paused, compute live total pause seconds
            total = state["accumulated_pause"]
            if state["paused"] and state["paused_at"] is not None:
                total += (datetime.now(timezone.utc) - state["paused_at"]).total_seconds()

            return PauseStatus(
                session_id=session_id,
                paused=state["paused"],
                paused_at=state["paused_at"],
                resumed_at=state["resumed_at"],
                total_pause_seconds=round(total, 3),
            )
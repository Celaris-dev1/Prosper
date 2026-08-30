"""Thread-safe pause state management for the game session."""

import threading
from datetime import datetime, timezone
from typing import Optional

from .models import PauseState, PauseStatus


class PauseService:
    """Manages the pause state of a single game session.

    All mutations are guarded by an RLock so the service is safe to share
    across threads (e.g. a FastAPI app serving concurrent requests).
    """

    def __init__(self) -> None:
        self._lock = threading.RLock()
        self._status = PauseStatus.RUNNING
        self._paused_at: Optional[datetime] = None
        self._resumed_at: Optional[datetime] = None
        self._pause_count = 0
        self._total_paused_seconds = 0.0

    def pause(self) -> PauseState:
        """Pause the game. Idempotent: pausing an already-paused game is a no-op."""
        with self._lock:
            if self._status is PauseStatus.PAUSED:
                return self.get_state()
            self._status = PauseStatus.PAUSED
            self._paused_at = datetime.now(timezone.utc)
            self._resumed_at = None
            self._pause_count += 1
            return self.get_state()

    def resume(self) -> PauseState:
        """Resume the game. Idempotent: resuming a running game is a no-op."""
        with self._lock:
            if self._status is PauseStatus.RUNNING:
                return self.get_state()
            now = datetime.now(timezone.utc)
            if self._paused_at is not None:
                self._total_paused_seconds += (now - self._paused_at).total_seconds()
            self._status = PauseStatus.RUNNING
            self._resumed_at = now
            self._paused_at = None
            return self.get_state()

    def get_state(self) -> PauseState:
        """Return a snapshot of the current pause state."""
        with self._lock:
            return PauseState(
                status=self._status,
                paused_at=self._paused_at,
                resumed_at=self._resumed_at,
                pause_count=self._pause_count,
                total_paused_seconds=self._total_paused_seconds,
            )

    def is_paused(self) -> bool:
        """Return True if the game is currently paused."""
        with self._lock:
            return self._status is PauseStatus.PAUSED

    def reset(self) -> PauseState:
        """Reset the pause state to a fresh running session."""
        with self._lock:
            self._status = PauseStatus.RUNNING
            self._paused_at = None
            self._resumed_at = None
            self._pause_count = 0
            self._total_paused_seconds = 0.0
            return self.get_state()
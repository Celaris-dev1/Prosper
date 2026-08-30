import time
from typing import Optional, Callable


class Countdown:
    """A countdown timer that supports pause, resume, reset, and overflow clamping."""

    def __init__(self, duration: float, on_timeout: Optional[Callable] = None) -> None:
        self._duration = duration
        self._remaining = duration
        self._running = False
        self._paused = False
        self._last_tick: Optional[float] = None
        self._on_timeout = on_timeout

    @property
    def remaining(self) -> float:
        """Get the remaining time (updates the timer first)."""
        self._update()
        return self._remaining

    @property
    def is_running(self) -> bool:
        return self._running

    @property
    def is_paused(self) -> bool:
        return self._paused

    def start(self) -> None:
        """Start the countdown from the current remaining time."""
        if self._running:
            return
        self._running = True
        self._paused = False
        self._last_tick = time.monotonic()

    def pause(self) -> None:
        """Pause the countdown, freezing the remaining time."""
        if not self._running or self._paused:
            return
        self._update()
        self._paused = True
        self._running = False

    def resume(self) -> None:
        """Resume a paused countdown."""
        if self._running or not self._paused:
            return
        self._running = True
        self._paused = False
        self._last_tick = time.monotonic()

    def reset(self, duration: Optional[float] = None) -> None:
        """Reset the countdown to the full duration (or a new one)."""
        if duration is not None:
            self._duration = duration
        self._remaining = self._duration
        self._running = False
        self._paused = False
        self._last_tick = None

    def _update(self) -> None:
        """Internal update: subtract elapsed time and handle timeout."""
        if not self._running or self._paused:
            return
        now = time.monotonic()
        delta = now - self._last_tick
        self._last_tick = now
        self._remaining -= delta
        if self._remaining <= 0:
            self._remaining = 0  # clamp at 0
            self._running = False
            if self._on_timeout:
                self._on_timeout()

    def tick(self) -> None:
        """Manually advance the timer (for game loop integration)."""
        self._update()

    def get_remaining(self) -> float:
        """Return the remaining time, updating first."""
        self._update()
        return self._remaining

    def is_timeout(self) -> bool:
        """Return True if the countdown has reached zero."""
        self._update()
        return self._remaining <= 0
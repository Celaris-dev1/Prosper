"""LevelTimer: manages timed levels with pause/resume and countdown."""

from typing import Callable, Optional


class LevelTimer:
    """Countdown timer for a level with pause/resume and reset."""

    def __init__(
        self,
        level_duration: float = 30.0,
        on_timeout: Optional[Callable[[], None]] = None,
    ) -> None:
        """Initialize timer.

        Args:
            level_duration: Duration of a level in seconds.
            on_timeout: Callback invoked when the timer reaches zero.
        """
        if level_duration <= 0:
            raise ValueError("level_duration must be positive")
        self._level_duration = float(level_duration)
        self._on_timeout = on_timeout
        self._remaining = self._level_duration
        self._running = False

    def start(self) -> None:
        """Start the countdown from the beginning."""
        self._remaining = self._level_duration
        self._running = True

    def pause(self) -> None:
        """Pause the countdown."""
        self._running = False

    def resume(self) -> None:
        """Resume the countdown if it was paused."""
        if self._remaining > 0:
            self._running = True

    def reset(self) -> None:
        """Reset to full duration and stop."""
        self._remaining = self._level_duration
        self._running = False

    def tick(self, delta: float) -> None:
        """Advance the timer by delta seconds.

        Args:
            delta: Time elapsed since last tick (seconds).
        """
        if not self._running:
            return
        self._remaining -= delta
        if self._remaining <= 0:
            self._remaining = 0.0
            self._running = False
            if self._on_timeout:
                self._on_timeout()

    def handle_focus_loss(self) -> None:
        """Pause timer when tab loses focus."""
        self.pause()

    def handle_focus_gain(self) -> None:
        """Resume timer when tab regains focus."""
        self.resume()

    def get_remaining(self) -> float:
        """Return remaining time in seconds."""
        return self._remaining

    @property
    def is_running(self) -> bool:
        return self._running
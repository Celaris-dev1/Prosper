from .events import EventEmitter
from .levels import LevelManager
from .countdown import Countdown


class TimerLevels:
    """High-level service that ties together level management, countdown, and events."""

    def __init__(self, initial_level: int = 1) -> None:
        self.events = EventEmitter()
        self.level_manager = LevelManager(initial_level)
        self.countdown: Countdown = None
        self._setup_level()

    def _setup_level(self) -> None:
        """Initialize the countdown for the current level and emit a start event."""
        duration = self.level_manager.get_duration()
        self.countdown = Countdown(duration, on_timeout=self._on_timeout)
        self.countdown.start()
        self.events.emit('level_start', self.level_manager.level, duration)

    def _on_timeout(self) -> None:
        """Handle timeout: emit event and advance to next level."""
        self.events.emit('timeout', self.level_manager.level)
        self.next_level()

    def next_level(self) -> None:
        """Advance to the next level and reset the timer."""
        new_level = self.level_manager.next_level()
        self._setup_level()
        self.events.emit('level_change', new_level)

    def pause(self) -> None:
        """Pause the current countdown."""
        self.countdown.pause()

    def resume(self) -> None:
        """Resume the current countdown."""
        self.countdown.resume()

    def reset(self) -> None:
        """Reset the service to level 1 and restart the timer."""
        self.level_manager.set_level(1)
        self._setup_level()
        self.events.emit('reset')

    def update(self) -> None:
        """Advance the timer (call from game loop)."""
        self.countdown.tick()

    @property
    def level(self) -> int:
        return self.level_manager.level

    @property
    def remaining_time(self) -> float:
        return self.countdown.get_remaining()
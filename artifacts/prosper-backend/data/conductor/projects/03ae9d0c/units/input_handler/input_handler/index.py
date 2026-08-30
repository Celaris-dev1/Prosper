"""Main InputHandler class that integrates keyboard and swipe input."""
from typing import Optional
from .keys import Direction, is_valid_direction
from .swipe import SwipeDetector
from .handlers import InputEventProcessor

class InputHandler:
    """
    Captures keyboard and touch/swipe input, converts to direction commands,
    and exposes the current direction to the game loop.
    """

    def __init__(self, debounce_ms: float = 50.0, min_swipe_distance: int = 30):
        self.processor = InputEventProcessor(debounce_ms)
        self.swipe_detector = SwipeDetector(min_swipe_distance)

    # --- Keyboard events ---
    def on_key_down(self, key: str) -> Optional[Direction]:
        """Handle a keydown event. Returns the new direction if accepted."""
        return self.processor.handle_key_down(key)

    def on_key_up(self, key: str) -> None:
        """Handle a keyup event."""
        self.processor.handle_key_up(key)

    # --- Touch events ---
    def on_touch_start(self, x: float, y: float) -> None:
        """Record touch start."""
        self.swipe_detector.start_touch(x, y)

    def on_touch_end(self, x: float, y: float) -> Optional[Direction]:
        """
        Handle touch end. Returns a direction if a valid swipe occurred,
        otherwise None.
        """
        direction = self.swipe_detector.end_touch(x, y)
        if direction is not None:
            return self.processor.handle_swipe(direction)
        return None

    def on_touch_cancel(self) -> None:
        """Cancel any in-progress swipe."""
        self.swipe_detector.cancel()

    # --- Window blur ---
    def on_blur(self) -> None:
        """Clear all held keys and reset state when window loses focus."""
        self.processor.clear()
        self.swipe_detector.cancel()

    # --- Public API ---
    def get_direction(self) -> Optional[Direction]:
        """Return the current direction (None if no input)."""
        return self.processor.get_direction()

    def reset(self) -> None:
        """Reset all state."""
        self.processor.clear()
        self.swipe_detector.cancel()
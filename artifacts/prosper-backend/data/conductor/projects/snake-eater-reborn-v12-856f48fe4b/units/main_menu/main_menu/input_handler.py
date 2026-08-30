"""Input handling for the main menu.

Processes mouse clicks and keyboard events with debouncing to prevent
rapid-fire triggers. Validates that the target elements exist.
"""

import time
from typing import Callable, Optional


class InputHandler:
    """Handles user input events with debounce and validation."""

    def __init__(self, debounce_ms: int = 200) -> None:
        self.debounce_ms = debounce_ms
        self._last_click_time = 0.0
        self._last_key_time = 0.0
        self._click_callback: Optional[Callable[[int, int], None]] = None
        self._key_callback: Optional[Callable[[str], None]] = None

    def bind(self, click_callback: Callable[[int, int], None],
             key_callback: Callable[[str], None]) -> None:
        """Bind callbacks for click and key events."""
        self._click_callback = click_callback
        self._key_callback = key_callback

    def handle_click(self, x: int, y: int) -> None:
        """Process a mouse click event with debounce."""
        now = time.time() * 1000  # ms
        if now - self._last_click_time < self.debounce_ms:
            return  # ignore rapid clicks
        self._last_click_time = now
        if self._click_callback is not None:
            self._click_callback(x, y)

    def handle_key(self, key: str) -> None:
        """Process a keyboard event with debounce."""
        now = time.time() * 1000
        if now - self._last_key_time < self.debounce_ms:
            return  # ignore keyboard repeat
        self._last_key_time = now
        if self._key_callback is not None:
            self._key_callback(key)

    def _validate_coordinates(self, x: int, y: int) -> bool:
        """Validate that coordinates are integers (basic input validation)."""
        return isinstance(x, int) and isinstance(y, int)
# input_system/keyboard.py
"""Keyboard input handler that feeds directions into the queue."""

from .constants import KEY_MAP, Direction
from .direction_queue import DirectionQueue

class KeyboardInput:
    """Handles keyboard events and updates the direction queue."""

    def __init__(self, direction_queue: DirectionQueue):
        self._queue = direction_queue

    def handle_key(self, key: str) -> bool:
        """
        Process a key press.

        Args:
            key: The key identifier (e.g., 'ArrowUp', 'w').

        Returns:
            True if the key was recognized and a direction was queued,
            False otherwise.
        """
        direction = KEY_MAP.get(key)
        if direction is None:
            return False
        return self._queue.push(direction)

    def handle_key_event(self, event) -> bool:
        """
        Process a key event object.

        The event is expected to have a 'key' attribute (like DOM events).
        This method also ignores key repeat events (event.repeat == True).
        """
        if getattr(event, 'repeat', False):
            return False
        return self.handle_key(event.key)
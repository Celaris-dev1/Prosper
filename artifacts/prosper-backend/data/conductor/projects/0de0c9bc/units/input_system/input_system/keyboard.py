"""Keyboard input handler that validates and queues direction changes."""

from typing import Optional, Tuple

from .constants import KEY_CODES, VALID_KEYS
from .queue import DirectionQueue


class KeyboardHandler:
    """Processes arrow key events and maintains the current direction."""

    def __init__(self, queue: Optional[DirectionQueue] = None) -> None:
        self.queue = queue if queue is not None else DirectionQueue()
        self.current_direction: Tuple[int, int] = (1, 0)  # default: right

    def handle_key(self, key_code: str) -> bool:
        """Validate a key code and queue the corresponding direction.

        Returns True if the key was accepted, False otherwise.
        """
        if key_code not in VALID_KEYS:
            return False

        direction = KEY_CODES[key_code]

        # Reject immediate reversal of the current direction
        if direction == (-self.current_direction[0], -self.current_direction[1]):
            return False

        return self.queue.push(direction)

    def get_next_direction(self) -> Tuple[int, int]:
        """Return the next direction to apply, updating current_direction."""
        next_dir = self.queue.pop()
        if next_dir is not None:
            self.current_direction = next_dir
        return self.current_direction

    def clear(self) -> None:
        """Clear the queue and reset direction to default."""
        self.queue.clear()
        self.current_direction = (1, 0)
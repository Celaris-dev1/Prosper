"""Keyboard event handler that validates and queues direction changes."""
from .validation import is_valid_key, validate_key
from .queue import DirectionQueue

class KeyboardHandler:
    """Processes raw key events and enqueues valid direction changes."""

    def __init__(self, queue=None):
        self.queue = queue if queue else DirectionQueue()
        self.enabled = True

    def enable(self):
        """Enable input processing."""
        self.enabled = True

    def disable(self):
        """Disable input processing."""
        self.enabled = False

    def handle_key(self, key, current_direction):
        """
        Validate a key press and enqueue the resulting direction.
        Returns the enqueued Direction, or None if the key is invalid,
        a reverse move, or input is disabled.
        """
        if not self.enabled:
            return None
        if not is_valid_key(key):
            return None
        new_dir = validate_key(current_direction, key)
        if new_dir is not None:
            self.queue.enqueue(new_dir)
        return new_dir
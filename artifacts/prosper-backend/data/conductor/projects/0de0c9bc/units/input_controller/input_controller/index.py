"""Main input controller for the snake game."""
from .constants import Direction
from .keyboard import KeyboardHandler
from .queue import DirectionQueue

class InputController:
    """
    Coordinates keyboard input, direction queueing, and state management.
    Handles rapid key presses, key repeat, and scene transitions.
    """

    def __init__(self, initial_direction=Direction.RIGHT):
        self.queue = DirectionQueue()
        self.keyboard = KeyboardHandler(self.queue)
        self.current_direction = initial_direction
        self.enabled = True

    def enable(self):
        """Enable input processing."""
        self.enabled = True
        self.keyboard.enable()

    def disable(self):
        """Disable input processing (e.g., during pause or game over)."""
        self.enabled = False
        self.keyboard.disable()

    def reset(self, initial_direction=Direction.RIGHT):
        """Clear the queue and reset to the initial direction."""
        self.queue.clear()
        self.current_direction = initial_direction
        self.enabled = True
        self.keyboard.enable()

    def handle_key_event(self, key):
        """
        Process a raw key event. The key is validated against the current
        direction and queued if valid. Ignores events when disabled.
        """
        if not self.enabled:
            return
        self.keyboard.handle_key(key, self.current_direction)

    def get_next_direction(self):
        """
        Return the next direction to move the snake.
        Dequeues the oldest queued direction if available, otherwise
        returns the current direction.
        """
        if not self.queue.is_empty():
            self.current_direction = self.queue.dequeue()
        return self.current_direction
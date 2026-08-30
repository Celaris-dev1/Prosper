"""Public entry point for the input system."""

from .keyboard import KeyboardHandler
from .queue import DirectionQueue


class InputSystem:
    """Facade that combines keyboard handling and direction queueing."""

    def __init__(self) -> None:
        self.queue = DirectionQueue()
        self.keyboard = KeyboardHandler(self.queue)

    def handle_key(self, key_code: str) -> bool:
        """Process a key press. Returns True if accepted."""
        return self.keyboard.handle_key(key_code)

    def get_direction(self) -> tuple:
        """Get the next direction to apply."""
        return self.keyboard.get_next_direction()

    def clear(self) -> None:
        """Clear all pending inputs and reset direction."""
        self.keyboard.clear()

    def reset(self) -> None:
        """Alias for clear()."""
        self.clear()
"""Snake logic package."""

from .state import SnakeState
from .movement import move
from .growth import add_growth


class Snake:
    """Main snake controller."""

    def __init__(self, width: int, height: int, initial_length: int = 3,
                 initial_direction: str = 'right'):
        self.state = SnakeState(width, height, initial_length, initial_direction)

    def tick(self) -> bool:
        """Advance one step. Returns True if alive."""
        return move(self.state)

    def change_direction(self, direction: str) -> bool:
        """Queue a direction change."""
        return self.state.queue_direction(direction)

    def eat(self, amount: int = 1) -> None:
        """Increase growth counter."""
        add_growth(self.state, amount)

    def reset(self) -> None:
        self.state.reset()

    @property
    def body(self):
        return self.state.body

    @property
    def alive(self):
        return self.state.alive


__all__ = ['Snake', 'SnakeState', 'move', 'add_growth']
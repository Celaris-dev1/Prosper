"""Main entry point for snake logic.

Provides a high-level Snake class that wraps SnakeState and movement/growth
functions, offering a simple API for game loops.
"""

from __future__ import annotations

from typing import List, Tuple, Optional

from .state import SnakeState, VALID_DIRECTIONS
from .movement import move_snake
from .growth import grow_snake


class Snake:
    """Facade for snake movement and growth."""

    def __init__(
        self,
        grid_width: int,
        grid_height: int,
        initial_length: int = 3,
        initial_direction: str = "right",
    ) -> None:
        """Initialize a new snake.

        Args:
            grid_width: Width of the grid.
            grid_height: Height of the grid.
            initial_length: Starting length.
            initial_direction: Starting direction (one of 'up', 'down', 'left', 'right').
        """
        self.state = SnakeState(
            grid_width=grid_width,
            grid_height=grid_height,
            initial_length=initial_length,
            initial_direction=initial_direction,
        )

    def set_direction(self, direction: str) -> bool:
        """Queue a direction change.

        Returns True if accepted, False otherwise.
        """
        return self.state.queue_direction(direction)

    def step(self) -> bool:
        """Advance the snake one tick.

        Returns True if the move succeeded, False if it caused a collision.
        """
        return move_snake(self.state)

    def grow(self, amount: int = 1) -> None:
        """Increase growth counter."""
        grow_snake(self.state, amount)

    def reset(self) -> None:
        """Reset the snake to its initial state."""
        self.state.reset()

    def get_body(self) -> List[Tuple[int, int]]:
        """Return a copy of the body segments (head first)."""
        return self.state.get_body()

    def get_head(self) -> Tuple[int, int]:
        """Return the head position."""
        return self.state.get_head()

    def get_direction(self) -> str:
        """Return the current direction."""
        return self.state.get_direction()

    def __repr__(self) -> str:
        return f"Snake(state={self.state!r})"
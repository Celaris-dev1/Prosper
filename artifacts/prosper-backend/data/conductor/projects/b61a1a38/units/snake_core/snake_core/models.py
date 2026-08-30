"""Data models for the snake game."""

from dataclasses import dataclass, field
from typing import List, Tuple

from .constants import GRID_SIZE, INITIAL_LENGTH

Point = Tuple[int, int]


@dataclass
class Snake:
    """Represents the snake's body and direction.

    body[0] is the head. The snake grows when `grow` is True.
    """

    body: List[Point] = field(default_factory=list)
    direction: str = 'RIGHT'
    grow: bool = False

    def __post_init__(self) -> None:
        if not self.body:
            # Initialize with head at center and body extending left
            center = (GRID_SIZE // 2, GRID_SIZE // 2)
            self.body = [
                (center[0] - i, center[1]) for i in range(INITIAL_LENGTH)
            ]
            self.direction = 'RIGHT'

    @property
    def head(self) -> Point:
        """Return the head position."""
        return self.body[0]

    def copy(self) -> 'Snake':
        """Return a deep copy of this snake."""
        return Snake(body=list(self.body), direction=self.direction, grow=self.grow)
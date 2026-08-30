"""Data models for the snake game."""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import List, Optional


class Direction(Enum):
    """Valid movement directions."""
    UP = (0, -1)
    DOWN = (0, 1)
    LEFT = (-1, 0)
    RIGHT = (1, 0)


@dataclass(frozen=True)
class Point:
    """Immutable 2D point."""
    x: int
    y: int

    def __add__(self, other: "Point") -> "Point":
        return Point(self.x + other.x, self.y + other.y)

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Point):
            return NotImplemented
        return self.x == other.x and self.y == other.y

    def __hash__(self) -> int:
        return hash((self.x, self.y))


@dataclass
class Snake:
    """Snake body as a list of points, head first."""
    body: List[Point] = field(default_factory=list)

    @property
    def head(self) -> Point:
        return self.body[0]

    def move(self, new_head: Point, grow: bool = False) -> None:
        """Advance snake by adding new head and optionally removing tail."""
        self.body.insert(0, new_head)
        if not grow:
            self.body.pop()


@dataclass
class Food:
    """Food pellet."""
    position: Point


@dataclass
class GameState:
    """Full game state snapshot."""
    width: int
    height: int
    snake: Snake
    food: Food
    score: int = 0
    game_over: bool = False
    win: bool = False
    direction: Direction = Direction.RIGHT
    last_direction: Optional[Direction] = None
"""Data models for the core gameplay logic."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import List, Optional


class Direction(str, Enum):
    """Valid movement directions for the snake."""

    UP = "up"
    DOWN = "down"
    LEFT = "left"
    RIGHT = "right"


@dataclass(frozen=True)
class Point:
    """A 2D coordinate on the game grid."""

    x: int
    y: int


@dataclass
class Snake:
    """The snake entity."""

    body: List[Point] = field(default_factory=list)
    direction: Direction = Direction.RIGHT
    grow_pending: int = 0

    @property
    def head(self) -> Point:
        """Return the current head position."""
        if not self.body:
            raise ValueError("Snake has no body")
        return self.body[0]

    def move(self) -> None:
        """Advance the snake one step in its current direction."""
        if not self.body:
            return
        head = self.head
        if self.direction == Direction.UP:
            new_head = Point(head.x, head.y - 1)
        elif self.direction == Direction.DOWN:
            new_head = Point(head.x, head.y + 1)
        elif self.direction == Direction.LEFT:
            new_head = Point(head.x - 1, head.y)
        elif self.direction == Direction.RIGHT:
            new_head = Point(head.x + 1, head.y)
        else:
            raise ValueError(f"Invalid direction: {self.direction}")

        self.body.insert(0, new_head)
        if self.grow_pending > 0:
            self.grow_pending -= 1
        else:
            self.body.pop()


@dataclass
class Food:
    """A food item on the grid."""

    position: Point


@dataclass
class GameConfig:
    """Configuration for a game instance."""

    width: int = 20
    height: int = 20
    initial_snake_length: int = 3
    win_score: Optional[int] = None  # If None, win when board is full


@dataclass
class GameState:
    """Full state of a game at a given moment."""

    game_id: str
    config: GameConfig
    snake: Snake
    food: Food
    score: int = 0
    game_over: bool = False
    won: bool = False

    def to_dict(self) -> dict:
        """Serialize to a plain dictionary for API responses."""
        return {
            "game_id": self.game_id,
            "width": self.config.width,
            "height": self.config.height,
            "snake": [
                {"x": p.x, "y": p.y} for p in self.snake.body
            ],
            "direction": self.snake.direction.value,
            "food": {"x": self.food.position.x, "y": self.food.position.y},
            "score": self.score,
            "game_over": self.game_over,
            "won": self.won,
        }
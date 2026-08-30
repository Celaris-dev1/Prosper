"""Data models for the Snake Eater Reborn game."""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import List, Optional


class Direction(str, Enum):
    """Valid movement directions."""
    UP = "up"
    DOWN = "down"
    LEFT = "left"
    RIGHT = "right"


class GameStatus(str, Enum):
    """Lifecycle status of a game."""
    ACTIVE = "active"
    WON = "won"
    LOST = "lost"


@dataclass(frozen=True)
class Position:
    """A 2D coordinate on the game board."""
    x: int
    y: int

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Position):
            return NotImplemented
        return self.x == other.x and self.y == other.y

    def __hash__(self) -> int:
        return hash((self.x, self.y))


@dataclass
class Snake:
    """The player's snake."""
    body: List[Position] = field(default_factory=list)
    direction: Direction = Direction.RIGHT

    @property
    def head(self) -> Position:
        """Return the head position (first element)."""
        if not self.body:
            raise ValueError("Snake body is empty")
        return self.body[0]

    def move(self, new_head: Position) -> None:
        """Move the snake: insert new head, drop tail unless growing."""
        self.body.insert(0, new_head)
        # Tail removal is handled by the service when not eating
        if len(self.body) > 1:
            self.body.pop()

    def grow(self, new_head: Position) -> None:
        """Grow the snake: insert new head, keep tail."""
        self.body.insert(0, new_head)


@dataclass
class Food:
    """A food pellet."""
    position: Position


@dataclass
class GameState:
    """Full state of a game instance."""
    game_id: str
    width: int
    height: int
    snake: Snake
    food: Food
    score: int = 0
    status: GameStatus = GameStatus.ACTIVE
    moves: int = 0

    def to_dict(self) -> dict:
        """Serialize to a plain dict for API responses."""
        return {
            "game_id": self.game_id,
            "width": self.width,
            "height": self.height,
            "snake": {
                "body": [{"x": p.x, "y": p.y} for p in self.snake.body],
                "direction": self.snake.direction.value,
            },
            "food": {"x": self.food.position.x, "y": self.food.position.y},
            "score": self.score,
            "status": self.status.value,
            "moves": self.moves,
        }
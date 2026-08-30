"""Data models for the Snake Eater Reborn game."""
from __future__ import annotations

import enum
import uuid
from dataclasses import dataclass, field
from typing import List, Optional


class Direction(str, enum.Enum):
    """Valid movement directions."""
    UP = "up"
    DOWN = "down"
    LEFT = "left"
    RIGHT = "right"


class GameStatus(str, enum.Enum):
    """Lifecycle status of a game."""
    ACTIVE = "active"
    WON = "won"
    LOST = "lost"


@dataclass(frozen=True)
class Point:
    """A 2D coordinate on the board."""
    x: int
    y: int

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Point):
            return NotImplemented
        return self.x == other.x and self.y == other.y

    def __hash__(self) -> int:
        return hash((self.x, self.y))


@dataclass
class GameConfig:
    """Configuration for a new game."""
    board_width: int = 20
    board_height: int = 20
    initial_snake_length: int = 3
    initial_direction: Direction = Direction.RIGHT
    win_length: Optional[int] = None  # None means win when board is full

    def __post_init__(self) -> None:
        if self.board_width < 5 or self.board_height < 5:
            raise ValueError("Board dimensions must be at least 5x5")
        if self.initial_snake_length < 1:
            raise ValueError("Initial snake length must be at least 1")
        if self.initial_snake_length > self.board_width * self.board_height:
            raise ValueError("Initial snake length cannot exceed board area")
        if self.win_length is not None:
            if self.win_length < self.initial_snake_length:
                raise ValueError("Win length must be >= initial snake length")
            if self.win_length > self.board_width * self.board_height:
                raise ValueError("Win length cannot exceed board area")


@dataclass
class GameState:
    """Full state of a game instance."""
    game_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    config: GameConfig = field(default_factory=GameConfig)
    snake: List[Point] = field(default_factory=list)
    food: Optional[Point] = None
    direction: Direction = Direction.RIGHT
    score: int = 0
    status: GameStatus = GameStatus.ACTIVE
    moves: int = 0

    def to_dict(self) -> dict:
        """Serialize to a JSON-friendly dict."""
        return {
            "game_id": self.game_id,
            "config": {
                "board_width": self.config.board_width,
                "board_height": self.config.board_height,
                "initial_snake_length": self.config.initial_snake_length,
                "initial_direction": self.config.initial_direction.value,
                "win_length": self.config.win_length,
            },
            "snake": [{"x": p.x, "y": p.y} for p in self.snake],
            "food": {"x": self.food.x, "y": self.food.y} if self.food else None,
            "direction": self.direction.value,
            "score": self.score,
            "status": self.status.value,
            "moves": self.moves,
        }
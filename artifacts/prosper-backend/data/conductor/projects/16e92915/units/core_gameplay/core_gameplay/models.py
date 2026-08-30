"""
Data models for the Snake game.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import List, Optional


class Direction(Enum):
    """Movement directions for the snake."""

    UP = (0, -1)
    DOWN = (0, 1)
    LEFT = (-1, 0)
    RIGHT = (1, 0)


class GameStatus(Enum):
    """Current state of the game."""

    ACTIVE = "active"
    WON = "won"
    LOST = "lost"


class PowerUpType(Enum):
    """Types of food/power-ups."""

    NORMAL = "normal"
    SLOW = "slow"
    SHIELD = "shield"


@dataclass(frozen=True)
class Position:
    """A 2D coordinate on the game grid."""

    x: int
    y: int

    def __add__(self, other: "Position") -> "Position":
        return Position(self.x + other.x, self.y + other.y)

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Position):
            return NotImplemented
        return self.x == other.x and self.y == other.y

    def __hash__(self) -> int:
        return hash((self.x, self.y))


@dataclass
class Snake:
    """The player-controlled snake."""

    body: List[Position] = field(default_factory=list)
    direction: Direction = Direction.RIGHT
    growth_pending: int = 0
    shield_active: bool = False

    @property
    def head(self) -> Position:
        """The head of the snake (first element of body)."""
        if not self.body:
            raise ValueError("Snake body is empty")
        return self.body[0]


@dataclass
class Food:
    """A food item on the board."""

    position: Position
    type: PowerUpType = PowerUpType.NORMAL
    points: int = 10


@dataclass
class Obstacle:
    """A static obstacle on the board."""

    position: Position


@dataclass
class GameState:
    """Full snapshot of the game at a given moment."""

    snake: Snake
    food: Food
    obstacles: List[Obstacle] = field(default_factory=list)
    score: int = 0
    level: int = 1
    speed: float = 1.0
    status: GameStatus = GameStatus.ACTIVE
    slow_remaining: int = 0  # ticks remaining for slow effect
    shield_remaining: int = 0  # ticks remaining for shield effect


@dataclass
class GameConfig:
    """Configuration parameters for a game session."""

    width: int = 20
    height: int = 20
    initial_speed: float = 1.0
    speed_increment: float = 0.1
    level_up_score: int = 50
    max_level: int = 10
    win_score: int = 500
    initial_snake_length: int = 3
    initial_snake_position: Position = Position(5, 5)
    initial_direction: Direction = Direction.RIGHT
    slow_duration: int = 10  # ticks
    shield_duration: int = 10  # ticks
    slow_points: int = 20
    shield_points: int = 30
    normal_points: int = 10
    obstacle_count_per_level: int = 3
    random_seed: Optional[int] = None
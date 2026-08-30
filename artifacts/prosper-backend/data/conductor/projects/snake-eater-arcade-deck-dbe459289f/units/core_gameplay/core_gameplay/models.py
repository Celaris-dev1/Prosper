"""Core data models for the Snake Eater Arcade Deck game.

This module defines the fundamental structures used across the game engine:
directions, points, power-ups, game state, and configuration.
All entities are immutable where possible and validated on creation.
"""

from __future__ import annotations

import enum
import random
from dataclasses import dataclass, field
from typing import List, Optional, Tuple


class Direction(enum.Enum):
    """Movement directions for the snake."""

    UP = (0, -1)
    DOWN = (0, 1)
    LEFT = (-1, 0)
    RIGHT = (1, 0)

    def __str__(self) -> str:
        return self.name


@dataclass(frozen=True)
class Point:
    """A 2D grid coordinate."""

    x: int
    y: int

    def __post_init__(self) -> None:
        if not isinstance(self.x, int) or not isinstance(self.y, int):
            raise TypeError("Point coordinates must be integers")
        if self.x < 0 or self.y < 0:
            raise ValueError("Point coordinates cannot be negative")

    def __add__(self, other: "Point") -> "Point":
        return Point(self.x + other.x, self.y + other.y)

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Point):
            return NotImplemented
        return self.x == other.x and self.y == other.y

    def __hash__(self) -> int:
        return hash((self.x, self.y))


class PowerUpType(enum.Enum):
    """Types of power-ups that can appear on the board."""

    GROW = "grow"          # Increases snake length
    SLOW = "slow"          # Temporarily reduces speed
    SHIELD = "shield"      # Protects against one collision


@dataclass(frozen=True)
class PowerUp:
    """A collectible power-up placed on the grid."""

    type: PowerUpType
    position: Point
    duration: int = 0  # Number of steps the effect lasts (0 = instant)

    def __post_init__(self) -> None:
        if not isinstance(self.type, PowerUpType):
            raise TypeError("type must be a PowerUpType")
        if not isinstance(self.position, Point):
            raise TypeError("position must be a Point")
        if self.duration < 0:
            raise ValueError("duration cannot be negative")


class GameStatus(enum.Enum):
    """Current state of the game."""

    PLAYING = "playing"
    WON = "won"
    LOST = "lost"


@dataclass
class GameState:
    """Mutable state of a running game."""

    snake: List[Point]
    direction: Direction
    food: Point
    score: int
    level: int
    speed: float
    powerups: List[PowerUp] = field(default_factory=list)
    obstacles: List[Point] = field(default_factory=list)
    status: GameStatus = GameStatus.PLAYING
    shield_active: bool = False
    slow_active: bool = False
    slow_remaining: int = 0
    shield_remaining: int = 0
    steps_taken: int = 0

    def __post_init__(self) -> None:
        if not self.snake:
            raise ValueError("Snake must have at least one segment")
        if not isinstance(self.direction, Direction):
            raise TypeError("direction must be a Direction")
        if not isinstance(self.food, Point):
            raise TypeError("food must be a Point")
        if self.score < 0:
            raise ValueError("score cannot be negative")
        if self.level < 1:
            raise ValueError("level must be at least 1")
        if self.speed <= 0:
            raise ValueError("speed must be positive")
        if self.status not in GameStatus:
            raise TypeError("status must be a GameStatus")
        # Validate that snake segments are unique (no self-overlap)
        if len(set(self.snake)) != len(self.snake):
            raise ValueError("Snake segments cannot overlap")
        # Validate that obstacles do not overlap with snake or food
        snake_set = set(self.snake)
        if self.food in snake_set:
            raise ValueError("Food cannot be on a snake segment")
        if any(obs in snake_set for obs in self.obstacles):
            raise ValueError("Obstacles cannot overlap snake")
        if self.food in self.obstacles:
            raise ValueError("Food cannot be on an obstacle")


@dataclass(frozen=True)
class GameConfig:
    """Configuration parameters for a game instance."""

    grid_width: int = 20
    grid_height: int = 20
    initial_snake_length: int = 3
    initial_speed: float = 5.0  # steps per second
    speed_increment_per_level: float = 1.0
    max_level: int = 10
    food_points: int = 10
    powerup_points: int = 20
    level_bonus: int = 100
    food_spawn_attempts: int = 100
    powerup_spawn_chance: float = 0.1  # per step
    powerup_duration: int = 10  # steps for SLOW/SHIELD
    random_seed: Optional[int] = None

    def __post_init__(self) -> None:
        if self.grid_width < 5 or self.grid_height < 5:
            raise ValueError("Grid dimensions must be at least 5x5")
        if self.initial_snake_length < 1:
            raise ValueError("Initial snake length must be at least 1")
        if self.initial_speed <= 0:
            raise ValueError("Initial speed must be positive")
        if self.speed_increment_per_level < 0:
            raise ValueError("Speed increment cannot be negative")
        if self.max_level < 1:
            raise ValueError("Max level must be at least 1")
        if self.food_points < 0 or self.powerup_points < 0 or self.level_bonus < 0:
            raise ValueError("Point values cannot be negative")
        if not 0.0 <= self.powerup_spawn_chance <= 1.0:
            raise ValueError("Power-up spawn chance must be between 0 and 1")
        if self.powerup_duration < 0:
            raise ValueError("Power-up duration cannot be negative")


DEFAULT_CONFIG = GameConfig()
"""Default configuration used when none is provided."""


def create_random_point(
    grid_width: int,
    grid_height: int,
    excluded: set[Point],
    rng: random.Random,
) -> Point:
    """Generate a random point within the grid, avoiding excluded positions.

    Args:
        grid_width: Width of the grid.
        grid_height: Height of the grid.
        excluded: Set of points that must be avoided.
        rng: Random number generator.

    Returns:
        A valid Point not in excluded.

    Raises:
        ValueError: If no free cell exists.
    """
    free_cells = [
        Point(x, y)
        for x in range(grid_width)
        for y in range(grid_height)
        if Point(x, y) not in excluded
    ]
    if not free_cells:
        raise ValueError("No free cells available")
    return rng.choice(free_cells)
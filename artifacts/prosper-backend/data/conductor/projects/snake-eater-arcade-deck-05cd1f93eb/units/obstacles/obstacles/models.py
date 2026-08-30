"""Data models for the obstacles service."""

from dataclasses import dataclass, field
from enum import Enum
from typing import List, Tuple


class ObstacleType(Enum):
    """Types of obstacles that can appear in the game maze."""

    WALL = "wall"
    BLOCK = "block"
    SPIKE = "spike"


@dataclass(frozen=True)
class Obstacle:
    """A single obstacle placed on the game grid.

    Attributes:
        x: Column index (0-based).
        y: Row index (0-based).
        obstacle_type: Type of obstacle.
    """

    x: int
    y: int
    obstacle_type: ObstacleType

    def __post_init__(self) -> None:
        if self.x < 0 or self.y < 0:
            raise ValueError("Obstacle coordinates must be non-negative.")
        if not isinstance(self.obstacle_type, ObstacleType):
            raise TypeError("obstacle_type must be an ObstacleType enum member.")


@dataclass
class Maze:
    """A rectangular grid containing obstacles.

    Attributes:
        width: Number of columns.
        height: Number of rows.
        obstacles: List of Obstacle instances.
    """

    width: int
    height: int
    obstacles: List[Obstacle] = field(default_factory=list)

    def __post_init__(self) -> None:
        if self.width <= 0 or self.height <= 0:
            raise ValueError("Maze dimensions must be positive integers.")
        # Validate obstacle positions are within bounds
        for obs in self.obstacles:
            if not (0 <= obs.x < self.width and 0 <= obs.y < self.height):
                raise ValueError(
                    f"Obstacle at ({obs.x}, {obs.y}) is outside maze bounds "
                    f"({self.width}x{self.height})."
                )

    def has_obstacle_at(self, x: int, y: int) -> bool:
        """Return True if an obstacle exists at the given coordinates."""
        return any(obs.x == x and obs.y == y for obs in self.obstacles)

    def get_obstacle_at(self, x: int, y: int) -> Obstacle | None:
        """Return the obstacle at the given coordinates, or None."""
        for obs in self.obstacles:
            if obs.x == x and obs.y == y:
                return obs
        return None
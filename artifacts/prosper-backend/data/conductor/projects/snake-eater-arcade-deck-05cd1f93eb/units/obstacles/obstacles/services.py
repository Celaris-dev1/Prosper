"""Service layer for obstacle generation and collision checks."""

import random
from typing import List, Tuple

from .models import Maze, Obstacle, ObstacleType


class ObstacleService:
    """Provides maze generation and collision detection for the game."""

    def __init__(self, random_seed: int | None = None) -> None:
        """Initialize the service with an optional random seed for reproducibility."""
        self._rng = random.Random(random_seed)

    def generate_maze(
        self,
        width: int,
        height: int,
        density: float = 0.2,
        obstacle_types: List[ObstacleType] | None = None,
    ) -> Maze:
        """Generate a maze with randomly placed obstacles.

        Args:
            width: Number of columns (must be > 0).
            height: Number of rows (must be > 0).
            density: Fraction of cells that should contain an obstacle (0.0–1.0).
            obstacle_types: List of obstacle types to use. Defaults to all types.

        Returns:
            A Maze instance with obstacles placed.

        Raises:
            ValueError: If width/height are non-positive or density is outside [0,1].
        """
        if width <= 0 or height <= 0:
            raise ValueError("width and height must be positive integers.")
        if not 0.0 <= density <= 1.0:
            raise ValueError("density must be between 0.0 and 1.0.")

        if obstacle_types is None:
            obstacle_types = list(ObstacleType)
        if not obstacle_types:
            raise ValueError("obstacle_types must not be empty.")

        total_cells = width * height
        num_obstacles = int(total_cells * density)

        # Randomly select unique cells for obstacles
        cells = [(x, y) for x in range(width) for y in range(height)]
        chosen_cells = self._rng.sample(cells, num_obstacles)

        obstacles: List[Obstacle] = []
        for x, y in chosen_cells:
            obs_type = self._rng.choice(obstacle_types)
            obstacles.append(Obstacle(x=x, y=y, obstacle_type=obs_type))

        return Maze(width=width, height=height, obstacles=obstacles)

    def is_collision(self, maze: Maze, x: int, y: int) -> bool:
        """Check if a position collides with any obstacle in the maze.

        Args:
            maze: The maze to check against.
            x: Column index.
            y: Row index.

        Returns:
            True if the position is occupied by an obstacle, False otherwise.
        """
        if not isinstance(maze, Maze):
            raise TypeError("maze must be a Maze instance.")
        if x < 0 or y < 0 or x >= maze.width or y >= maze.height:
            # Out of bounds is considered a collision (wall)
            return True
        return maze.has_obstacle_at(x, y)

    def get_obstacle_at(self, maze: Maze, x: int, y: int) -> Obstacle | None:
        """Return the obstacle at a position, or None if none exists.

        Args:
            maze: The maze to query.
            x: Column index.
            y: Row index.

        Returns:
            The Obstacle if present, otherwise None.
        """
        if not isinstance(maze, Maze):
            raise TypeError("maze must be a Maze instance.")
        if x < 0 or y < 0 or x >= maze.width or y >= maze.height:
            return None
        return maze.get_obstacle_at(x, y)
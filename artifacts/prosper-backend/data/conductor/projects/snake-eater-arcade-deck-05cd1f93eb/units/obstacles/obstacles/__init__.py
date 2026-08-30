"""Obstacles service package.

Public API:
- ObstacleType
- Obstacle
- Maze
- ObstacleService
"""

from .models import ObstacleType, Obstacle, Maze
from .services import ObstacleService

__all__ = ["ObstacleType", "Obstacle", "Maze", "ObstacleService"]
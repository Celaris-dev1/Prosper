"""Input handling for Snake game.

Validates direction changes and prevents reversing into itself.
"""
from enum import Enum
from typing import Optional

from .constants import KEY_MAPPINGS


class Direction(str, Enum):
    """Valid movement directions."""
    UP = "UP"
    DOWN = "DOWN"
    LEFT = "LEFT"
    RIGHT = "RIGHT"


class InputHandler:
    """Processes raw input and returns a validated direction change."""

    @staticmethod
    def parse_key(key: str) -> Optional[Direction]:
        """Convert a key string to a Direction, or None if invalid."""
        key = key.lower().strip()
        if key in KEY_MAPPINGS:
            return Direction(KEY_MAPPINGS[key])
        return None

    @staticmethod
    def validate_direction(current: Direction, new: Direction) -> bool:
        """Check if moving to 'new' is allowed given current direction.

        A move is disallowed if it would reverse the snake (e.g., moving LEFT
        while currently moving RIGHT).
        """
        opposites = {
            Direction.UP: Direction.DOWN,
            Direction.DOWN: Direction.UP,
            Direction.LEFT: Direction.RIGHT,
            Direction.RIGHT: Direction.LEFT,
        }
        return opposites[current] != new
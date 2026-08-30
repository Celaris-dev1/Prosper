"""Key mappings and direction constants for the input handler."""
from enum import Enum
from typing import Optional

class Direction(Enum):
    UP = "up"
    DOWN = "down"
    LEFT = "left"
    RIGHT = "right"

# Whitelist of valid direction values
VALID_DIRECTIONS = {d.value for d in Direction}

# Mapping from keyboard key codes to directions
KEY_TO_DIRECTION = {
    "ArrowUp": Direction.UP,
    "w": Direction.UP,
    "W": Direction.UP,
    "ArrowDown": Direction.DOWN,
    "s": Direction.DOWN,
    "S": Direction.DOWN,
    "ArrowLeft": Direction.LEFT,
    "a": Direction.LEFT,
    "A": Direction.LEFT,
    "ArrowRight": Direction.RIGHT,
    "d": Direction.RIGHT,
    "D": Direction.RIGHT,
}

# Set of all keys we care about (for quick lookup)
VALID_KEYS = set(KEY_TO_DIRECTION.keys())

def key_to_direction(key: str) -> Optional[Direction]:
    """Convert a keyboard key string to a Direction, or None if not recognized."""
    return KEY_TO_DIRECTION.get(key)

def is_valid_direction(value: str) -> bool:
    """Check if a string is a valid direction value."""
    return value in VALID_DIRECTIONS

def opposite(direction: Direction) -> Direction:
    """Return the opposite direction."""
    opposites = {
        Direction.UP: Direction.DOWN,
        Direction.DOWN: Direction.UP,
        Direction.LEFT: Direction.RIGHT,
        Direction.RIGHT: Direction.LEFT,
    }
    return opposites[direction]
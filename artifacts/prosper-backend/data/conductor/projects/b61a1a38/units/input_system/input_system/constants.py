# input_system/constants.py
"""Constants for the input system."""

from enum import Enum

class Direction(Enum):
    UP = (0, -1)
    DOWN = (0, 1)
    LEFT = (-1, 0)
    RIGHT = (1, 0)
    NONE = (0, 0)

# Mapping of key codes to directions
KEY_MAP = {
    'ArrowUp': Direction.UP,
    'ArrowDown': Direction.DOWN,
    'ArrowLeft': Direction.LEFT,
    'ArrowRight': Direction.RIGHT,
    'w': Direction.UP,
    's': Direction.DOWN,
    'a': Direction.LEFT,
    'd': Direction.RIGHT,
    'W': Direction.UP,
    'S': Direction.DOWN,
    'A': Direction.LEFT,
    'D': Direction.RIGHT,
}

# Maximum queue size to prevent memory issues
MAX_QUEUE_SIZE = 10
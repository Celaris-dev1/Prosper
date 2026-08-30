"""
Shared math and random utilities.
"""

import random
from typing import Tuple, Any


def random_int(min_val: int, max_val: int) -> int:
    """Return a random integer in [min_val, max_val] inclusive."""
    if min_val > max_val:
        raise ValueError("min_val must be <= max_val")
    return random.randint(min_val, max_val)


def random_position(grid_size: int) -> Tuple[int, int]:
    """Return a random (x, y) position within the grid."""
    if grid_size <= 0:
        raise ValueError("grid_size must be positive")
    return (random_int(0, grid_size - 1), random_int(0, grid_size - 1))


def distance(pos1: Tuple[int, int], pos2: Tuple[int, int]) -> float:
    """Euclidean distance between two points."""
    return ((pos1[0] - pos2[0]) ** 2 + (pos1[1] - pos2[1]) ** 2) ** 0.5


def clamp(value: Any, min_val: Any, max_val: Any) -> Any:
    """Clamp value to [min_val, max_val]."""
    if min_val > max_val:
        raise ValueError("min_val must be <= max_val")
    return max(min_val, min(max_val, value))
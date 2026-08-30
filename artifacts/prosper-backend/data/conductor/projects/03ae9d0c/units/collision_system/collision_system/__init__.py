"""
Collision detection system for Snake Eater Reborn.

Provides a single entry point `detect_collision` that checks for wall and
self collisions given the snake's head, body, and grid dimensions.
"""

from .walls import check_wall_collision
from .self_collision import check_self_collision

__all__ = ["detect_collision"]


def detect_collision(head, body, grid_width, grid_height):
    """
    Determine if the snake's head collides with a wall or its own body.

    Args:
        head (tuple): (x, y) coordinates of the head.
        body (list): List of (x, y) tuples representing all snake segments,
                     with the head at index 0.
        grid_width (int): Width of the game grid (positive integer).
        grid_height (int): Height of the game grid (positive integer).

    Returns:
        str or None: 'wall' if head is out of bounds, 'self' if head overlaps
                     a body segment (excluding the head), None otherwise.

    Raises:
        ValueError: If any input is invalid (non-integer coordinates, non-positive
                    grid dimensions, malformed body list).
    """
    # --- Input validation ---
    if not isinstance(head, (tuple, list)) or len(head) != 2:
        raise ValueError("head must be a tuple/list of two integers")
    x, y = head
    if not isinstance(x, int) or not isinstance(y, int):
        raise ValueError("head coordinates must be integers")

    if not isinstance(grid_width, int) or not isinstance(grid_height, int):
        raise ValueError("grid dimensions must be integers")
    if grid_width <= 0 or grid_height <= 0:
        raise ValueError("grid dimensions must be positive integers")

    if not isinstance(body, list):
        raise ValueError("body must be a list of (x, y) tuples")
    for seg in body:
        if not isinstance(seg, (tuple, list)) or len(seg) != 2:
            raise ValueError("each body segment must be a tuple/list of two integers")
        if not all(isinstance(v, int) for v in seg):
            raise ValueError("body segment coordinates must be integers")

    # --- Collision checks ---
    if check_wall_collision(head, grid_width, grid_height):
        return "wall"

    if check_self_collision(head, body):
        return "self"

    return None
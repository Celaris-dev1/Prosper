"""
Collision detection helpers.
"""
from .constants import GRID_WIDTH, GRID_HEIGHT

def check_wall_collision(position):
    """
    Return True if position is outside the grid boundaries.
    """
    x, y = position
    return x < 0 or x >= GRID_WIDTH or y < 0 or y >= GRID_HEIGHT

def check_self_collision(snake):
    """Delegate to snake's self-collision method."""
    return snake.check_self_collision()
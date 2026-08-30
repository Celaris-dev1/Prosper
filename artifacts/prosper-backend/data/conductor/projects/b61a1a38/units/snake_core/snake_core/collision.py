"""Collision detection for the snake."""

from .models import Snake
from .constants import GRID_SIZE


def check_wall_collision(snake: Snake, grid_size: int = GRID_SIZE) -> bool:
    """Return True if the snake's head is outside the grid."""
    x, y = snake.head
    return x < 0 or x >= grid_size or y < 0 or y >= grid_size


def check_self_collision(snake: Snake) -> bool:
    """Return True if the snake's head collides with its body (excluding head)."""
    head = snake.head
    return head in snake.body[1:]
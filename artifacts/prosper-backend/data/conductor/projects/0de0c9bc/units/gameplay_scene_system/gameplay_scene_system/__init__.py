from .snake import Snake
from .food import Food
from .collisions import (
    check_wall_collision,
    check_self_collision,
    check_food_collision,
    check_game_over,
)

__all__ = [
    "Snake",
    "Food",
    "check_wall_collision",
    "check_self_collision",
    "check_food_collision",
    "check_game_over",
]
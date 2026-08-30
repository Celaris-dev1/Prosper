from typing import Tuple
from .snake import Snake

def check_wall_collision(head: Tuple[int, int], grid_width: int, grid_height: int) -> bool:
    x, y = head
    return x < 0 or x >= grid_width or y < 0 or y >= grid_height

def check_self_collision(snake: Snake) -> bool:
    return snake.check_self_collision()

def check_food_collision(head: Tuple[int, int], food_position: Tuple[int, int]) -> bool:
    return head == food_position
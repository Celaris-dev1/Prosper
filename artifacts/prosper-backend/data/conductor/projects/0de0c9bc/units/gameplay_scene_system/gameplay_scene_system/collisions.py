from typing import List, Tuple

Point = Tuple[int, int]

def check_wall_collision(head: Point, grid_width: int, grid_height: int) -> bool:
    x, y = head
    return x < 0 or x >= grid_width or y < 0 or y >= grid_height

def check_self_collision(snake_body: List[Point]) -> bool:
    # Head collides with any other segment
    head = snake_body[0]
    return head in snake_body[1:]

def check_food_collision(head: Point, food_position: Point) -> bool:
    return head == food_position
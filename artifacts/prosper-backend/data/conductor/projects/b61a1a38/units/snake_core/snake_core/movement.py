"""Movement logic for the snake."""

from .models import Snake, Point
from .constants import DIRECTIONS


def step(snake: Snake, direction: str) -> Snake:
    """Return a new Snake after moving one step in the given direction.

    Invalid directions are ignored and the snake's current direction is used.
    The `grow` flag is consumed (set to False) in the returned snake.
    """
    if direction not in DIRECTIONS:
        direction = snake.direction

    dx, dy = DIRECTIONS[direction]
    new_head: Point = (snake.head[0] + dx, snake.head[1] + dy)

    # Drop the tail unless growing
    new_body = [new_head] + snake.body[:-1]
    if snake.grow:
        new_body.append(snake.body[-1])

    return Snake(body=new_body, direction=direction, grow=False)
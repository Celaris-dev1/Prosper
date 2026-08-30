"""Food consumption and eat detection logic."""
from .constants import GRID_WIDTH, GRID_HEIGHT

def check_eat(head_position, food_positions):
    """
    Check if the snake head overlaps any food item.
    :param head_position: (x, y) tuple of the snake head.
    :param food_positions: list of (x, y) tuples for current food.
    :return: index of the eaten food in food_positions, or -1 if none.
    """
    for i, food in enumerate(food_positions):
        if head_position == food:
            return i
    return -1

def handle_consumption(snake, food_positions, score, food_index):
    """
    Process eating a food item: grow the snake and increment score.
    :param snake: snake_core object (must have grow() method).
    :param food_positions: list of (x, y) tuples for current food.
    :param score: current score.
    :param food_index: index of the food being eaten.
    :return: (updated_food_positions, new_score)
    """
    if food_index < 0 or food_index >= len(food_positions):
        raise ValueError("Invalid food index")

    # Trigger growth via snake_core
    snake.grow()

    # Remove the eaten food
    updated_food = food_positions[:food_index] + food_positions[food_index+1:]

    # Increment score (e.g., +10 per food)
    new_score = score + 10

    return updated_food, new_score

def has_free_cells(snake_body, food_positions):
    """
    Check if there is at least one free cell left on the grid.
    :param snake_body: list of (x, y) tuples.
    :param food_positions: list of (x, y) tuples.
    :return: True if free cells exist, False otherwise.
    """
    occupied = set(snake_body) | set(food_positions)
    total_cells = GRID_WIDTH * GRID_HEIGHT
    return len(occupied) < total_cells
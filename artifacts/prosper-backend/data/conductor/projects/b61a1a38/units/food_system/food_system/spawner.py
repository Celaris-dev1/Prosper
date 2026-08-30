"""Food spawning logic."""
import random
from .constants import GRID_WIDTH, GRID_HEIGHT

class FoodSpawner:
    """Handles placement of food on empty grid cells."""

    def __init__(self, seed=None):
        """
        Initialize the spawner with an optional seed for deterministic behavior.
        :param seed: int or None. If provided, the random generator is seeded.
        """
        self.random = random.Random(seed)

    def get_free_cells(self, snake_body, food_positions):
        """
        Compute all grid cells not occupied by the snake or existing food.
        :param snake_body: list of (x, y) tuples representing snake segments.
        :param food_positions: list of (x, y) tuples for current food.
        :return: set of free (x, y) cells.
        """
        occupied = set(snake_body) | set(food_positions)
        all_cells = {(x, y) for x in range(GRID_WIDTH) for y in range(GRID_HEIGHT)}
        return all_cells - occupied

    def spawn_food(self, snake_body, food_positions):
        """
        Spawn a new food item at a random free cell.
        :param snake_body: list of (x, y) tuples.
        :param food_positions: list of (x, y) tuples for current food.
        :return: (x, y) tuple for new food, or None if no free cells.
        """
        free_cells = self.get_free_cells(snake_body, food_positions)
        if not free_cells:
            return None
        return self.random.choice(list(free_cells))
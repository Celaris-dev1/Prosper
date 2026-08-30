"""Food spawner that places food at random free grid cells."""
import random
from .events import food_events
from core_config import GRID_WIDTH, GRID_HEIGHT, MAX_FOODS, MAX_SPAWN_RETRIES
from snake_logic import Snake
from collision_system import is_free_cell

class FoodSpawner:
    """Spawns food at random free positions, respecting snake body and existing foods."""
    def __init__(self, grid_width=GRID_WIDTH, grid_height=GRID_HEIGHT,
                 max_foods=MAX_FOODS, max_retries=MAX_SPAWN_RETRIES, rng=None):
        self.grid_width = grid_width
        self.grid_height = grid_height
        self.max_foods = max_foods
        self.max_retries = max_retries
        self.rng = rng or random.Random()

    def spawn_food(self, snake_body, current_foods):
        """
        Attempt to spawn a new food item.
        Returns (x, y) if successful, None if no free cells (win condition).
        """
        if len(current_foods) >= self.max_foods:
            return None  # already at max

        # Collect occupied cells
        occupied = set(snake_body)
        occupied.update(current_foods)

        # Try to find a free cell
        for _ in range(self.max_retries):
            x = self.rng.randint(0, self.grid_width - 1)
            y = self.rng.randint(0, self.grid_height - 1)
            if (x, y) not in occupied:
                # Validate with collision system (should be free)
                if is_free_cell((x, y), snake_body, current_foods):
                    food_events.emit('food_spawned', x, y)
                    return (x, y)

        # No free cell found after retries -> win condition
        food_events.emit('no_free_cells')
        return None
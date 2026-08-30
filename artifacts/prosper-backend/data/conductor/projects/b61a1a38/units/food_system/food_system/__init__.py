"""Food system package."""
from .constants import GRID_WIDTH, GRID_HEIGHT, DEFAULT_FOOD_COUNT, MAX_FOOD_COUNT, DEFAULT_SEED
from .spawner import FoodSpawner
from .consumption import check_eat, handle_consumption, has_free_cells

__all__ = [
    "GRID_WIDTH",
    "GRID_HEIGHT",
    "DEFAULT_FOOD_COUNT",
    "MAX_FOOD_COUNT",
    "DEFAULT_SEED",
    "FoodSpawner",
    "check_eat",
    "handle_consumption",
    "has_free_cells",
]
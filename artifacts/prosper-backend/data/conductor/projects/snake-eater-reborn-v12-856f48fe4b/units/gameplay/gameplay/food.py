import random
from typing import List, Tuple

class Food:
    def __init__(self, grid_width: int, grid_height: int):
        self.grid_width = grid_width
        self.grid_height = grid_height
        self.position: Tuple[int, int] = (0, 0)
        self.spawn_count = 0
        self.max_spawn_attempts = 3

    def spawn(self, occupied_positions: List[Tuple[int, int]]) -> Tuple[int, int]:
        """Spawn food at a random position not occupied by the snake. Retry up to 3 times."""
        for _ in range(self.max_spawn_attempts):
            x = random.randint(0, self.grid_width - 1)
            y = random.randint(0, self.grid_height - 1)
            candidate = (x, y)
            if candidate not in occupied_positions:
                self.position = candidate
                self.spawn_count += 1
                return candidate
        # If all attempts fail, fallback to scanning all cells (should be rare)
        all_cells = [(x, y) for x in range(self.grid_width) for y in range(self.grid_height)]
        available = [cell for cell in all_cells if cell not in occupied_positions]
        if available:
            self.position = random.choice(available)
            self.spawn_count += 1
            return self.position
        # No available cells (snake fills grid) -> raise or return None? We'll raise.
        raise RuntimeError("No available cells for food spawn")

    def get_position(self) -> Tuple[int, int]:
        return self.position
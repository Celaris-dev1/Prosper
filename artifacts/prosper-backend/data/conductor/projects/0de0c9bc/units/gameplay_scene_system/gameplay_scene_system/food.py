import random
from typing import List, Tuple, Optional
from dataclasses import dataclass

Point = Tuple[int, int]

@dataclass
class Food:
    position: Optional[Point] = None

    def spawn(self, grid_width: int, grid_height: int, occupied: List[Point]) -> bool:
        # Find a free cell
        free_cells = [(x, y) for x in range(grid_width) for y in range(grid_height) if (x, y) not in occupied]
        if not free_cells:
            self.position = None
            return False
        self.position = random.choice(free_cells)
        return True

    def is_at(self, point: Point) -> bool:
        return self.position == point
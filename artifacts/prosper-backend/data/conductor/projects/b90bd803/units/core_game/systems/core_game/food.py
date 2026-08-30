"""
Food class: manages food position and spawning on empty cells.
"""
import random
from .constants import GRID_WIDTH, GRID_HEIGHT

class Food:
    def __init__(self, x=None, y=None):
        """Initialize food at given position, or randomly if not provided."""
        if x is not None and y is not None:
            self.position = (x, y)
        else:
            self.position = None

    def spawn(self, occupied_cells):
        """
        Spawn food on a random empty cell.
        occupied_cells: iterable of (x, y) tuples that are occupied (snake body).
        Returns True if food placed, False if grid full (no empty cells).
        """
        all_cells = [(x, y) for x in range(GRID_WIDTH) for y in range(GRID_HEIGHT)]
        empty_cells = [cell for cell in all_cells if cell not in occupied_cells]
        if not empty_cells:
            return False
        self.position = random.choice(empty_cells)
        return True

    def is_eaten_by(self, snake_head):
        """Return True if snake head is on food position."""
        return self.position == snake_head
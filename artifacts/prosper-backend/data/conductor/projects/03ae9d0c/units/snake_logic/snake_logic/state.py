"""Snake state management."""

from typing import List, Tuple


class SnakeState:
    """Holds the snake's body, direction, and growth state."""

    VALID_DIRECTIONS = {'up', 'down', 'left', 'right'}
    MAX_QUEUE = 3

    def __init__(self, width: int, height: int, initial_length: int = 3,
                 initial_direction: str = 'right'):
        if width <= 0 or height <= 0:
            raise ValueError("Grid dimensions must be positive")
        if initial_length < 1:
            raise ValueError("Initial length must be at least 1")
        if initial_direction not in self.VALID_DIRECTIONS:
            raise ValueError(f"Invalid direction: {initial_direction}")
        self.width = width
        self.height = height
        self.initial_length = initial_length
        self.initial_direction = initial_direction
        self.reset()

    def reset(self) -> None:
        """Reset snake to initial state."""
        # Place snake in the middle, heading right by default.
        start_x = self.width // 2
        start_y = self.height // 2
        self.body = []
        for i in range(self.initial_length):
            self.body.append((start_x - i, start_y))
        self.direction = self.initial_direction
        self.direction_queue = []
        self.growth_counter = 0
        self.alive = True

    def queue_direction(self, direction: str) -> bool:
        """Queue a direction change. Returns True if accepted."""
        if direction not in self.VALID_DIRECTIONS:
            return False
        if len(self.direction_queue) >= self.MAX_QUEUE:
            return False
        # Prevent reversing into itself.
        if self.direction_queue:
            last = self.direction_queue[-1]
        else:
            last = self.direction
        if self._is_opposite(last, direction):
            return False
        self.direction_queue.append(direction)
        return True

    @staticmethod
    def _is_opposite(d1: str, d2: str) -> bool:
        opposites = {
            'up': 'down',
            'down': 'up',
            'left': 'right',
            'right': 'left'
        }
        return opposites.get(d1) == d2

    def validate(self) -> bool:
        """Check state integrity. Returns False if corrupted."""
        if not self.body:
            return False
        if not all(isinstance(p, tuple) and len(p) == 2 and
                   isinstance(p[0], int) and isinstance(p[1], int)
                   for p in self.body):
            return False
        if self.direction not in self.VALID_DIRECTIONS:
            return False
        if not isinstance(self.growth_counter, int) or self.growth_counter < 0:
            return False
        if not isinstance(self.alive, bool):
            return False
        return True
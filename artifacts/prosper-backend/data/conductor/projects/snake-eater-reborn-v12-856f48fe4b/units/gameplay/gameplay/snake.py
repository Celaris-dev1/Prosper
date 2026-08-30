from enum import Enum
from typing import List, Tuple

class Direction(Enum):
    UP = (0, -1)
    DOWN = (0, 1)
    LEFT = (-1, 0)
    RIGHT = (1, 0)

class Snake:
    def __init__(self, start_pos: Tuple[int, int] = (5, 5), start_dir: Direction = Direction.RIGHT, initial_length: int = 3):
        self.direction = start_dir
        self.segments: List[Tuple[int, int]] = []
        # Build initial snake body: head at start_pos, then extend backwards
        for i in range(initial_length):
            x = start_pos[0] - i * start_dir.value[0]
            y = start_pos[1] - i * start_dir.value[1]
            self.segments.append((x, y))
        self.growth_pending = 0

    def get_head(self) -> Tuple[int, int]:
        return self.segments[0]

    def get_segments(self) -> List[Tuple[int, int]]:
        return self.segments.copy()

    def set_direction(self, new_dir: Direction) -> bool:
        # Ignore reverse moves
        if (new_dir.value[0] + self.direction.value[0] == 0 and
            new_dir.value[1] + self.direction.value[1] == 0):
            return False
        self.direction = new_dir
        return True

    def move(self) -> Tuple[int, int]:
        head = self.get_head()
        new_head = (head[0] + self.direction.value[0], head[1] + self.direction.value[1])
        self.segments.insert(0, new_head)
        if self.growth_pending > 0:
            self.growth_pending -= 1
        else:
            self.segments.pop()
        return new_head

    def grow(self, amount: int = 1):
        self.growth_pending += amount

    def check_self_collision(self) -> bool:
        head = self.get_head()
        # Check if head collides with any other segment (excluding head itself)
        return head in self.segments[1:]
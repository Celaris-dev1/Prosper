from dataclasses import dataclass, field
from typing import List, Tuple

Point = Tuple[int, int]

@dataclass
class Snake:
    body: List[Point] = field(default_factory=list)
    direction: Point = (1, 0)  # (dx, dy)
    grow_pending: int = 0

    def __init__(self, start_pos: Point = (0, 0), initial_length: int = 3):
        # Build body from start_pos going left (negative x) so head is at start_pos
        self.body = [(start_pos[0] - i, start_pos[1]) for i in range(initial_length)]
        self.direction = (1, 0)
        self.grow_pending = 0

    @property
    def head(self) -> Point:
        return self.body[0]

    def change_direction(self, new_direction: Point) -> None:
        # Prevent reversing into itself
        if (new_direction[0] * -1, new_direction[1] * -1) != self.direction:
            self.direction = new_direction

    def move(self) -> None:
        new_head = (self.head[0] + self.direction[0], self.head[1] + self.direction[1])
        self.body.insert(0, new_head)
        if self.grow_pending > 0:
            self.grow_pending -= 1
        else:
            self.body.pop()

    def grow(self, amount: int = 1) -> None:
        self.grow_pending += amount

    def contains(self, point: Point) -> bool:
        return point in self.body

    def __len__(self):
        return len(self.body)
from dataclasses import dataclass
from enum import Enum
from typing import Tuple

class ObstacleType(Enum):
    WALL = "wall"
    BLOCK = "block"
    SPIKE = "spike"

@dataclass(frozen=True)
class Obstacle:
    x: int
    y: int
    obstacle_type: ObstacleType
    width: int = 1
    height: int = 1

    @property
    def position(self) -> Tuple[int, int]:
        return (self.x, self.y)
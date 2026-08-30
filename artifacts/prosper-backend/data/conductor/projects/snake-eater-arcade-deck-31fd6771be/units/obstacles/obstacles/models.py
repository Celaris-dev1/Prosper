from dataclasses import dataclass
from typing import Tuple, Dict, Any

@dataclass(frozen=True)
class Position:
    x: int
    y: int

    def __post_init__(self):
        if self.x < 0 or self.y < 0:
            raise ValueError("Position coordinates must be non-negative")

    def as_tuple(self) -> Tuple[int, int]:
        return (self.x, self.y)

@dataclass(frozen=True)
class Obstacle:
    position: Position
    obstacle_type: str  # e.g., "wall", "block", "maze"

    def to_dict(self) -> Dict[str, Any]:
        return {
            "x": self.position.x,
            "y": self.position.y,
            "type": self.obstacle_type
        }
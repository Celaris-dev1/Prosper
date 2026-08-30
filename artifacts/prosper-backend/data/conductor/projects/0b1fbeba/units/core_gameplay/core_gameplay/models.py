from enum import Enum
from dataclasses import dataclass, field
from typing import List, Optional


class Direction(str, Enum):
    UP = "up"
    DOWN = "down"
    LEFT = "left"
    RIGHT = "right"


class GameStatus(str, Enum):
    PLAYING = "playing"
    GAME_OVER = "game_over"
    WON = "won"


@dataclass(frozen=True)
class Position:
    x: int
    y: int

    def __add__(self, other: "Position") -> "Position":
        return Position(self.x + other.x, self.y + other.y)

    def __eq__(self, other):
        return isinstance(other, Position) and self.x == other.x and self.y == other.y

    def __hash__(self):
        return hash((self.x, self.y))


@dataclass
class GameState:
    width: int
    height: int
    snake: List[Position] = field(default_factory=list)
    direction: Direction = Direction.RIGHT
    food: Optional[Position] = None
    score: int = 0
    status: GameStatus = GameStatus.PLAYING
    tick_count: int = 0
from enum import Enum
from typing import List, Tuple
from dataclasses import dataclass, field


class Direction(str, Enum):
    UP = "up"
    DOWN = "down"
    LEFT = "left"
    RIGHT = "right"


class GameStatus(str, Enum):
    ACTIVE = "active"
    WON = "won"
    LOST = "lost"


@dataclass
class Snake:
    body: List[Tuple[int, int]] = field(default_factory=list)  # head first
    direction: Direction = Direction.RIGHT


@dataclass
class Food:
    position: Tuple[int, int]


@dataclass
class GameState:
    grid_width: int
    grid_height: int
    snake: Snake
    food: Food
    score: int = 0
    status: GameStatus = GameStatus.ACTIVE
    moves: int = 0
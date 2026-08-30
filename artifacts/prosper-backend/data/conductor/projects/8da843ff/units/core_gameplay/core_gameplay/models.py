from dataclasses import dataclass
from enum import Enum
from typing import List, Tuple

class Direction(Enum):
    UP = (0, -1)
    DOWN = (0, 1)
    LEFT = (-1, 0)
    RIGHT = (1, 0)

class GameStatus(Enum):
    PLAYING = "playing"
    WON = "won"
    LOST = "lost"

@dataclass
class Player:
    x: int
    y: int

@dataclass
class Collectible:
    x: int
    y: int
    collected: bool = False

@dataclass
class Obstacle:
    x: int
    y: int

@dataclass
class GameState:
    width: int
    height: int
    player: Player
    collectibles: List[Collectible]
    obstacles: List[Obstacle]
    score: int = 0
    time_remaining: float = 60.0
    status: GameStatus = GameStatus.PLAYING
    moves: int = 0
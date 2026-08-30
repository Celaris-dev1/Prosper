from dataclasses import dataclass, field
from enum import Enum
from typing import List


class ObjectType(Enum):
    FRUIT = "fruit"
    BOMB = "bomb"


@dataclass
class Player:
    x: float
    y: float
    width: float
    height: float
    speed: float


@dataclass
class FallingObject:
    obj_type: ObjectType
    x: float
    y: float
    radius: float
    speed: float


@dataclass
class GameState:
    player: Player
    objects: List[FallingObject] = field(default_factory=list)
    score: int = 0
    lives: int = 3
    game_over: bool = False
    win: bool = False
    time: float = 0.0
    spawn_interval: float = 1.0
    time_since_spawn: float = 0.0
from enum import Enum
from dataclasses import dataclass, field
from typing import List, Optional


class Direction(Enum):
    UP = (0, -1)
    DOWN = (0, 1)
    LEFT = (-1, 0)
    RIGHT = (1, 0)


@dataclass(frozen=True)
class Point:
    x: int
    y: int

    def __add__(self, other: "Point") -> "Point":
        return Point(self.x + other.x, self.y + other.y)

    def __eq__(self, other):
        return isinstance(other, Point) and self.x == other.x and self.y == other.y

    def __hash__(self):
        return hash((self.x, self.y))


class PowerUpType(Enum):
    SLOW_GROWTH = "slow_growth"
    SHIELD = "shield"


@dataclass
class PowerUp:
    position: Point
    type: PowerUpType
    duration: int = 0  # for shield, number of ticks; for slow growth, unused


@dataclass
class Obstacle:
    position: Point


@dataclass
class LevelConfig:
    width: int
    height: int
    speed: float  # ticks per second
    obstacles: List[Point] = field(default_factory=list)
    power_up_spawn_interval: int = 10  # ticks between power-up spawns
    food_count: int = 1


@dataclass
class Snake:
    body: List[Point] = field(default_factory=list)
    direction: Direction = Direction.RIGHT
    growth_pending: int = 0
    shield_active: bool = False
    shield_ticks: int = 0

    @property
    def head(self) -> Optional[Point]:
        return self.body[0] if self.body else None

    def move(self, new_direction: Direction, grow: bool = False) -> None:
        head = self.head
        if head is None:
            return
        new_head = head + Point(*new_direction.value)
        self.body.insert(0, new_head)
        if not grow and self.growth_pending > 0:
            self.growth_pending -= 1
            grow = True
        if not grow:
            self.body.pop()
        self.direction = new_direction


@dataclass
class GameState:
    level: int = 1
    score: int = 0
    snake: Snake = field(default_factory=Snake)
    food: List[Point] = field(default_factory=list)
    power_ups: List[PowerUp] = field(default_factory=list)
    obstacles: List[Obstacle] = field(default_factory=list)
    config: LevelConfig = field(default_factory=LevelConfig)
    game_over: bool = False
    won: bool = False
    tick_count: int = 0
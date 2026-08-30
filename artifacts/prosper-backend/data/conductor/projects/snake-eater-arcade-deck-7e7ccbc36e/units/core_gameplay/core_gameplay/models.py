from enum import Enum
from typing import List, Optional, Tuple


class Direction(Enum):
    UP = (0, -1)
    DOWN = (0, 1)
    LEFT = (-1, 0)
    RIGHT = (1, 0)


class Point:
    def __init__(self, x: int, y: int):
        self.x = x
        self.y = y

    def __eq__(self, other):
        if isinstance(other, Point):
            return self.x == other.x and self.y == other.y
        return False

    def __hash__(self):
        return hash((self.x, self.y))

    def __repr__(self):
        return f"Point({self.x}, {self.y})"


class PowerUpType(Enum):
    SLOW_GROWTH = "slow_growth"
    SHIELD = "shield"


class PowerUp:
    def __init__(self, position: Point, type: PowerUpType):
        self.position = position
        self.type = type


class GameStatus(Enum):
    PLAYING = "playing"
    WON = "won"
    LOST = "lost"


class GameConfig:
    def __init__(self, width: int = 20, height: int = 20, initial_speed: float = 1.0,
                 win_score: int = 100, obstacles: Optional[List[Point]] = None):
        self.width = width
        self.height = height
        self.initial_speed = initial_speed
        self.win_score = win_score
        self.obstacles = obstacles if obstacles else []


class GameState:
    def __init__(self, config: GameConfig):
        self.config = config
        self.snake = [Point(config.width // 2, config.height // 2)]
        self.direction = Direction.RIGHT
        self.food = None
        self.powerups = []
        self.score = 0
        self.level = 1
        self.speed = config.initial_speed
        self.status = GameStatus.PLAYING
        self.growth_pending = 0
        self.shield_active = False
        self.slow_growth_active = False
        self.steps = 0

    def to_dict(self):
        return {
            "snake": [(p.x, p.y) for p in self.snake],
            "direction": self.direction.name,
            "food": (self.food.x, self.food.y) if self.food else None,
            "powerups": [{"position": (p.position.x, p.position.y), "type": p.type.value} for p in self.powerups],
            "score": self.score,
            "level": self.level,
            "speed": self.speed,
            "status": self.status.value,
            "shield_active": self.shield_active,
            "slow_growth_active": self.slow_growth_active,
            "steps": self.steps,
        }
from dataclasses import dataclass, field
from enum import Enum
from typing import List, Optional


class PowerUpType(str, Enum):
    SLOW_GROWTH = "slow_growth"
    SHIELD = "shield"
    SPEED_BOOST = "speed_boost"


@dataclass(frozen=True)
class Obstacle:
    x: int
    y: int
    width: int = 1
    height: int = 1


@dataclass(frozen=True)
class PowerUpConfig:
    type: PowerUpType
    x: int
    y: int
    duration: Optional[float] = None  # seconds, if applicable


@dataclass(frozen=True)
class LevelConfig:
    level_number: int
    speed: float  # units per second
    obstacles: List[Obstacle] = field(default_factory=list)
    power_ups: List[PowerUpConfig] = field(default_factory=list)
    score_to_advance: int = 100
    time_limit: Optional[float] = None  # seconds


@dataclass
class LevelState:
    current_level: int = 1
    score: int = 0
    lives: int = 3
    shield_active: bool = False
    shield_remaining: float = 0.0
    slow_growth_active: bool = False
    slow_growth_remaining: float = 0.0
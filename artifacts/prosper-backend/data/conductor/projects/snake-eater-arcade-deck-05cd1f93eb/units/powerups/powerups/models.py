from enum import Enum
from dataclasses import dataclass
from datetime import datetime, timedelta


class PowerUpType(str, Enum):
    SPEED = "speed"
    SHIELD = "shield"
    DOUBLE_POINTS = "double_points"
    INVINCIBILITY = "invincibility"


@dataclass
class PowerUp:
    id: int
    name: str
    type: PowerUpType
    effect_value: float
    duration_seconds: int


@dataclass
class ActiveEffect:
    powerup_id: int
    player_id: int
    start_time: datetime
    end_time: datetime
    active: bool = True

    @property
    def remaining_seconds(self) -> int:
        if not self.active:
            return 0
        remaining = (self.end_time - datetime.now()).total_seconds()
        return max(0, int(remaining))
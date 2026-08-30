"""Data models for the Fruit Catch game engine."""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from enum import Enum
from typing import List, Optional


class PlayerAction(str, Enum):
    """Valid player input actions."""

    LEFT = "left"
    RIGHT = "right"
    STOP = "stop"


@dataclass
class Fruit:
    """A falling fruit that the player wants to catch."""

    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    x: float = 0.0
    y: float = 0.0
    speed: float = 100.0
    radius: float = 10.0


@dataclass
class Bomb:
    """A falling bomb that the player must avoid."""

    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    x: float = 0.0
    y: float = 0.0
    speed: float = 80.0
    radius: float = 12.0


@dataclass
class GameState:
    """Complete state of a single game session."""

    game_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    width: float = 800.0
    height: float = 600.0
    basket_x: float = 400.0
    basket_width: float = 100.0
    basket_height: float = 20.0
    basket_speed: float = 300.0
    score: int = 0
    missed_bombs: int = 0
    max_missed_bombs: int = 3
    fruits: List[Fruit] = field(default_factory=list)
    bombs: List[Bomb] = field(default_factory=list)
    game_over: bool = False
    last_update: float = 0.0
    spawn_interval: float = 1.0
    fruit_speed_range: tuple[float, float] = (100.0, 200.0)
    bomb_speed_range: tuple[float, float] = (80.0, 150.0)
    time_since_spawn: float = 0.0

    @property
    def basket_y(self) -> float:
        """Y coordinate of the top of the basket."""
        return self.height - self.basket_height

    def to_dict(self) -> dict:
        """Serialize to a plain dictionary for API responses."""
        return {
            "game_id": self.game_id,
            "width": self.width,
            "height": self.height,
            "basket_x": self.basket_x,
            "basket_width": self.basket_width,
            "basket_height": self.basket_height,
            "basket_speed": self.basket_speed,
            "score": self.score,
            "missed_bombs": self.missed_bombs,
            "max_missed_bombs": self.max_missed_bombs,
            "fruits": [
                {"id": f.id, "x": f.x, "y": f.y, "speed": f.speed, "radius": f.radius}
                for f in self.fruits
            ],
            "bombs": [
                {"id": b.id, "x": b.x, "y": b.y, "speed": b.speed, "radius": b.radius}
                for b in self.bombs
            ],
            "game_over": self.game_over,
            "last_update": self.last_update,
            "spawn_interval": self.spawn_interval,
            "fruit_speed_range": list(self.fruit_speed_range),
            "bomb_speed_range": list(self.bomb_speed_range),
            "time_since_spawn": self.time_since_spawn,
        }
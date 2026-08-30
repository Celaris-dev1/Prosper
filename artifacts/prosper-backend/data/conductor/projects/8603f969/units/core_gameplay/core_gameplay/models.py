"""Data models for the Fruit Catch game."""

from __future__ import annotations

import enum
import uuid
from dataclasses import dataclass, field
from typing import List


class ItemType(enum.Enum):
    """Type of falling item."""

    FRUIT = "fruit"
    BOMB = "bomb"


class Direction(enum.Enum):
    """Player movement direction."""

    LEFT = "left"
    RIGHT = "right"


@dataclass
class Item:
    """A falling item (fruit or bomb)."""

    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    type: ItemType = ItemType.FRUIT
    x: float = 0.0
    y: float = 0.0
    speed: float = 100.0  # pixels per second
    radius: float = 15.0


@dataclass
class GameState:
    """Full state of a game session."""

    width: int = 800
    height: int = 600
    basket_x: float = 400.0
    basket_width: int = 100
    basket_y: int = 550
    items: List[Item] = field(default_factory=list)
    score: int = 0
    lives: int = 3
    game_over: bool = False
    game_speed: float = 1.0
    spawn_interval: float = 1.0  # seconds between spawns
    time_since_spawn: float = 0.0
    time_elapsed: float = 0.0
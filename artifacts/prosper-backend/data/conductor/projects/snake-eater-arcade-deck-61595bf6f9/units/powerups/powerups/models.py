"""Data models for powerups."""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Optional, Tuple


class PowerUpType(str, Enum):
    """Types of powerups available in the game."""

    GROW = "grow"          # Grows the snake
    SLOW = "slow"          # Slows the snake
    SHIELD = "shield"      # Protects the snake from collision


@dataclass
class PowerUp:
    """Represents a powerup instance in the game world."""

    position: Tuple[int, int]
    type: PowerUpType
    duration: Optional[float] = None  # seconds; None means permanent until collected
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    active: bool = True
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))

    def __post_init__(self) -> None:
        """Validate fields after initialization."""
        if not isinstance(self.position, tuple) or len(self.position) != 2:
            raise ValueError("position must be a tuple of (x, y)")
        if not all(isinstance(coord, int) and coord >= 0 for coord in self.position):
            raise ValueError("position coordinates must be non-negative integers")
        if not isinstance(self.type, PowerUpType):
            raise ValueError("type must be a PowerUpType")
        if self.duration is not None and self.duration <= 0:
            raise ValueError("duration must be positive or None")
        if not isinstance(self.active, bool):
            raise ValueError("active must be a boolean")
        if not isinstance(self.created_at, datetime):
            raise ValueError("created_at must be a datetime")
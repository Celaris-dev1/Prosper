"""Data models for powerups."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Optional
from uuid import uuid4


class PowerUpType(str, Enum):
    """Types of powerups available in the game."""

    SLOW_GROWTH = "slow_growth"
    SHIELD = "shield"
    SPEED_BOOST = "speed_boost"


class PowerUpState(str, Enum):
    """Lifecycle states of a powerup."""

    ACTIVE = "active"
    EXPIRED = "expired"
    CONSUMED = "consumed"


@dataclass
class PowerUp:
    """Represents a powerup instance in the game world.

    Attributes:
        id: Unique identifier.
        type: Type of powerup.
        x: X coordinate on the game grid.
        y: Y coordinate on the game grid.
        state: Current lifecycle state.
        duration: Duration in seconds (None for permanent effects).
        created_at: Unix timestamp when spawned.
        expires_at: Unix timestamp when the effect expires (None if permanent).
    """

    id: str = field(default_factory=lambda: str(uuid4()))
    type: PowerUpType
    x: int
    y: int
    state: PowerUpState = PowerUpState.ACTIVE
    duration: Optional[float] = None
    created_at: float = field(default_factory=lambda: __import__("time").time())
    expires_at: Optional[float] = None

    def __post_init__(self) -> None:
        """Validate coordinates and set expiration if duration is provided."""
        if self.x < 0 or self.y < 0:
            raise ValueError("Coordinates must be non-negative")
        if self.duration is not None and self.duration <= 0:
            raise ValueError("Duration must be positive")
        if self.duration is not None:
            self.expires_at = self.created_at + self.duration
        else:
            self.expires_at = None
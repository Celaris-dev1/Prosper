"""
Projectile physics and state.
"""

from dataclasses import dataclass
from typing import Optional
import math


@dataclass
class Projectile:
    id: str
    weapon_id: str
    owner_id: str
    position: tuple  # (x, y, z)
    direction: tuple  # (x, y, z) normalized
    speed: float
    damage: float
    range: float
    max_range: float
    traveled: float = 0.0
    active: bool = True

    def __post_init__(self):
        # Normalize direction
        length = math.sqrt(sum(c*c for c in self.direction))
        if length == 0:
            raise ValueError("Direction vector cannot be zero")
        self.direction = tuple(c / length for c in self.direction)
        self.max_range = self.range

    def update(self, dt: float) -> None:
        """Advance projectile position by dt seconds."""
        if not self.active:
            return
        step = self.speed * dt
        self.traveled += step
        if self.traveled > self.max_range:
            self.active = False
            return
        self.position = tuple(
            p + d * step for p, d in zip(self.position, self.direction)
        )

    def expired(self) -> bool:
        return not self.active or self.traveled >= self.max_range

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "weapon_id": self.weapon_id,
            "owner_id": self.owner_id,
            "position": list(self.position),
            "direction": list(self.direction),
            "damage": self.damage,
            "traveled": self.traveled,
            "active": self.active,
        }
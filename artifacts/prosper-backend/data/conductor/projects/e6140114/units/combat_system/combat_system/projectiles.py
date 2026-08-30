"""
Projectile entity and physics.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Optional, Tuple

@dataclass
class Projectile:
    """
    Server-authoritative projectile.
    All positions are in world units (floats).
    """
    id: str
    owner_id: str
    weapon_id: str
    damage: float
    speed: float
    max_range: float
    position: Tuple[float, float, float]
    velocity: Tuple[float, float, float]
    traveled: float = 0.0
    active: bool = True

    def update(self, dt: float) -> None:
        """Advance projectile by dt seconds."""
        if not self.active:
            return

        # Move along velocity vector
        dx = self.velocity[0] * dt
        dy = self.velocity[1] * dt
        dz = self.velocity[2] * dt
        self.position = (self.position[0] + dx,
                         self.position[1] + dy,
                         self.position[2] + dz)

        # Update traveled distance
        dist = math.sqrt(dx*dx + dy*dy + dz*dz)
        self.traveled += dist

        # Deactivate if out of range
        if self.traveled >= self.max_range:
            self.active = False

    def deactivate(self) -> None:
        """Mark projectile as inactive (hit or expired)."""
        self.active = False

    def to_dict(self) -> dict:
        """Serialization for network transmission."""
        return {
            "id": self.id,
            "owner_id": self.owner_id,
            "weapon_id": self.weapon_id,
            "damage": self.damage,
            "position": list(self.position),
            "velocity": list(self.velocity),
            "active": self.active,
        }
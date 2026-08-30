"""Projectile physics and collision detection."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import List, Tuple


@dataclass
class Projectile:
    """A moving projectile with simple physics."""

    position: Tuple[float, float, float]
    velocity: Tuple[float, float, float]
    damage: float
    owner_id: str
    lifetime: float
    radius: float = 0.2
    active: bool = True
    age: float = 0.0

    def update(self, dt: float) -> None:
        """Advance projectile position and age."""
        if not self.active:
            return

        self.position = (
            self.position[0] + self.velocity[0] * dt,
            self.position[1] + self.velocity[1] * dt,
            self.position[2] + self.velocity[2] * dt,
        )
        self.age += dt
        if self.age >= self.lifetime:
            self.active = False

    def check_collision(
        self, target_position: Tuple[float, float, float], target_radius: float
    ) -> bool:
        """Check if this projectile collides with a spherical target."""
        if not self.active:
            return False

        dx = self.position[0] - target_position[0]
        dy = self.position[1] - target_position[1]
        dz = self.position[2] - target_position[2]
        dist_sq = dx * dx + dy * dy + dz * dz
        combined_radius = self.radius + target_radius
        return dist_sq <= combined_radius * combined_radius

    def deactivate(self) -> None:
        """Mark projectile as inactive (e.g., after hit)."""
        self.active = False
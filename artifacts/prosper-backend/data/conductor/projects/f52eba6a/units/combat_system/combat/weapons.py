"""Weapon definitions and firing logic."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Optional, Tuple

from .projectiles import Projectile


@dataclass
class Weapon:
    """Base weapon class. All weapons inherit from this."""

    name: str
    damage: float
    fire_rate: float  # shots per second
    projectile_speed: float
    projectile_lifetime: float
    projectile_radius: float = 0.2

    def fire(
        self,
        origin: Tuple[float, float, float],
        direction: Tuple[float, float, float],
        owner_id: str,
    ) -> Optional[Projectile]:
        """Create a projectile from this weapon.

        Args:
            origin: Spawn position (x, y, z).
            direction: Normalized direction vector.
            owner_id: ID of the player who fired.

        Returns:
            A Projectile instance, or None if direction is invalid.
        """
        # Validate inputs
        if not isinstance(origin, tuple) or len(origin) != 3:
            raise ValueError("origin must be a 3-tuple of floats")
        if not isinstance(direction, tuple) or len(direction) != 3:
            raise ValueError("direction must be a 3-tuple of floats")

        # Normalize direction
        length = (direction[0] ** 2 + direction[1] ** 2 + direction[2] ** 2) ** 0.5
        if length == 0:
            return None
        norm_dir = (direction[0] / length, direction[1] / length, direction[2] / length)

        velocity = (
            norm_dir[0] * self.projectile_speed,
            norm_dir[1] * self.projectile_speed,
            norm_dir[2] * self.projectile_speed,
        )

        return Projectile(
            position=origin,
            velocity=velocity,
            damage=self.damage,
            owner_id=owner_id,
            lifetime=self.projectile_lifetime,
            radius=self.projectile_radius,
        )


class Blaster(Weapon):
    """Standard rapid-fire blaster."""

    def __init__(self):
        super().__init__(
            name="Blaster",
            damage=10.0,
            fire_rate=5.0,
            projectile_speed=30.0,
            projectile_lifetime=2.0,
            projectile_radius=0.15,
        )


class Railgun(Weapon):
    """High-damage, slow-firing railgun."""

    def __init__(self):
        super().__init__(
            name="Railgun",
            damage=50.0,
            fire_rate=0.8,
            projectile_speed=80.0,
            projectile_lifetime=1.5,
            projectile_radius=0.1,
        )


class PlasmaCannon(Weapon):
    """Area-damage plasma cannon with slower projectiles."""

    def __init__(self):
        super().__init__(
            name="PlasmaCannon",
            damage=25.0,
            fire_rate=2.0,
            projectile_speed=20.0,
            projectile_lifetime=3.0,
            projectile_radius=0.4,
        )
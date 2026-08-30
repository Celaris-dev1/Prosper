"""Weapon definitions and firing logic."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Optional

from .projectiles import Projectile, ProjectileType


class WeaponType(Enum):
    LASER = "laser"
    PLASMA = "plasma"
    MISSILE = "missile"


@dataclass(frozen=True)
class WeaponConfig:
    """Immutable configuration for a weapon type."""

    weapon_type: WeaponType
    damage: float
    fire_rate: float  # shots per second
    projectile_speed: float
    projectile_lifetime: float  # seconds
    projectile_radius: float
    spread: float = 0.0  # radians, total spread angle
    projectile_count: int = 1  # projectiles per shot (e.g., shotgun)
    cooldown: float = 0.0  # seconds between shots, overrides fire_rate if >0

    def __post_init__(self) -> None:
        if self.damage <= 0:
            raise ValueError("damage must be positive")
        if self.fire_rate <= 0:
            raise ValueError("fire_rate must be positive")
        if self.projectile_speed <= 0:
            raise ValueError("projectile_speed must be positive")
        if self.projectile_lifetime <= 0:
            raise ValueError("projectile_lifetime must be positive")
        if self.projectile_radius <= 0:
            raise ValueError("projectile_radius must be positive")
        if self.spread < 0:
            raise ValueError("spread cannot be negative")
        if self.projectile_count < 1:
            raise ValueError("projectile_count must be at least 1")
        if self.cooldown < 0:
            raise ValueError("cooldown cannot be negative")


# Default weapon configurations
DEFAULT_WEAPONS: dict[WeaponType, WeaponConfig] = {
    WeaponType.LASER: WeaponConfig(
        weapon_type=WeaponType.LASER,
        damage=10.0,
        fire_rate=10.0,
        projectile_speed=800.0,
        projectile_lifetime=2.0,
        projectile_radius=3.0,
    ),
    WeaponType.PLASMA: WeaponConfig(
        weapon_type=WeaponType.PLASMA,
        damage=25.0,
        fire_rate=4.0,
        projectile_speed=500.0,
        projectile_lifetime=3.0,
        projectile_radius=6.0,
        spread=0.2,
        projectile_count=3,
    ),
    WeaponType.MISSILE: WeaponConfig(
        weapon_type=WeaponType.MISSILE,
        damage=50.0,
        fire_rate=1.0,
        projectile_speed=300.0,
        projectile_lifetime=5.0,
        projectile_radius=8.0,
    ),
}


class Weapon:
    """A weapon instance attached to a ship.

    Handles cooldown and firing logic. The weapon is stateful per ship.
    """

    def __init__(self, config: WeaponConfig) -> None:
        self.config = config
        self._cooldown_timer = 0.0

    @property
    def is_ready(self) -> bool:
        return self._cooldown_timer <= 0.0

    def update(self, dt: float) -> None:
        """Decrement cooldown timer."""
        if self._cooldown_timer > 0:
            self._cooldown_timer = max(0.0, self._cooldown_timer - dt)

    def fire(
        self,
        origin_x: float,
        origin_y: float,
        angle: float,
        ship_velocity_x: float = 0.0,
        ship_velocity_y: float = 0.0,
    ) -> list[Projectile]:
        """Fire the weapon, returning a list of projectiles.

        Args:
            origin_x, origin_y: Ship's position.
            angle: Aim direction in radians (0 = +x axis).
            ship_velocity_x, ship_velocity_y: Ship's velocity to add to projectiles.
        """
        if not self.is_ready:
            return []

        # Reset cooldown
        cooldown = self.config.cooldown if self.config.cooldown > 0 else 1.0 / self.config.fire_rate
        self._cooldown_timer = cooldown

        projectiles: list[Projectile] = []
        count = self.config.projectile_count
        if count == 1:
            angles = [angle]
        else:
            # Spread evenly around the aim angle
            half_spread = self.config.spread / 2.0
            step = self.config.spread / (count - 1) if count > 1 else 0.0
            angles = [angle - half_spread + i * step for i in range(count)]

        for a in angles:
            vx = self.config.projectile_speed * math.cos(a) + ship_velocity_x
            vy = self.config.projectile_speed * math.sin(a) + ship_velocity_y
            proj = Projectile(
                x=origin_x,
                y=origin_y,
                vx=vx,
                vy=vy,
                damage=self.config.damage,
                radius=self.config.projectile_radius,
                lifetime=self.config.projectile_lifetime,
                projectile_type=self.config.weapon_type,
            )
            projectiles.append(proj)

        return projectiles


import math  # placed here to avoid circular import issues
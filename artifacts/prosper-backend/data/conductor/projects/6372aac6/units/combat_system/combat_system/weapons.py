"""Weapon definitions and firing logic."""
from __future__ import annotations

import uuid
from typing import Dict, Optional

from .models import DamageType, ShipClass, WeaponStats, Projectile


class Weapon:
    """A weapon instance attached to a ship."""

    def __init__(self, stats: WeaponStats):
        self.stats = stats
        self.last_fire_time: float = 0.0

    def can_fire(self, current_time: float) -> bool:
        """Check if the weapon can fire at the given time."""
        return current_time - self.last_fire_time >= 1.0 / self.stats.fire_rate

    def fire(
        self,
        owner_id: str,
        origin: tuple[float, float, float],
        target_position: tuple[float, float, float],
        current_time: float,
        target_id: Optional[str] = None,
    ) -> Optional[Projectile]:
        """
        Fire a projectile from origin toward target_position.
        Returns a Projectile if fired, else None.
        """
        if not self.can_fire(current_time):
            return None

        # Calculate direction vector
        dx = target_position[0] - origin[0]
        dy = target_position[1] - origin[1]
        dz = target_position[2] - origin[2]
        distance = (dx**2 + dy**2 + dz**2) ** 0.5
        if distance == 0:
            return None

        # Normalize direction
        ux, uy, uz = dx / distance, dy / distance, dz / distance

        # Velocity vector
        speed = self.stats.projectile_speed
        velocity = (ux * speed, uy * speed, uz * speed)

        projectile = Projectile(
            id=str(uuid.uuid4()),
            owner_id=owner_id,
            weapon_stats=self.stats,
            position=origin,
            velocity=velocity,
            target_id=target_id,
            damage=self.stats.damage,
            damage_type=self.stats.damage_type,
        )
        self.last_fire_time = current_time
        return projectile


# Preset weapon stats for each ship class (simplified for now)
WEAPON_PRESETS: Dict[ShipClass, WeaponStats] = {
    ShipClass.FRIGATE: WeaponStats(
        name="Light Autocannon",
        damage=10.0,
        damage_type=DamageType.KINETIC,
        projectile_speed=500.0,
        fire_rate=5.0,
        range=1000.0,
    ),
    ShipClass.DESTROYER: WeaponStats(
        name="Pulse Laser",
        damage=20.0,
        damage_type=DamageType.ENERGY,
        projectile_speed=800.0,
        fire_rate=3.0,
        range=1500.0,
    ),
    ShipClass.CRUISER: WeaponStats(
        name="Plasma Cannon",
        damage=35.0,
        damage_type=DamageType.EXPLOSIVE,
        projectile_speed=600.0,
        fire_rate=2.0,
        range=2000.0,
    ),
    ShipClass.BATTLESHIP: WeaponStats(
        name="Heavy Railgun",
        damage=60.0,
        damage_type=DamageType.KINETIC,
        projectile_speed=1000.0,
        fire_rate=1.0,
        range=2500.0,
    ),
    ShipClass.CARRIER: WeaponStats(
        name="Missile Battery",
        damage=80.0,
        damage_type=DamageType.EXPLOSIVE,
        projectile_speed=400.0,
        fire_rate=0.5,
        range=3000.0,
    ),
    ShipClass.MOTHER_SHIP: WeaponStats(
        name="Antimatter Lance",
        damage=150.0,
        damage_type=DamageType.ENERGY,
        projectile_speed=1200.0,
        fire_rate=0.2,
        range=4000.0,
    ),
}
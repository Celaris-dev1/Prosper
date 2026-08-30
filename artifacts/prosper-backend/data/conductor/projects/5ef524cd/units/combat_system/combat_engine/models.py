"""Data models for the combat system."""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import List, Optional, Tuple
import uuid


class DamageType(str, Enum):
    """Types of damage dealt by weapons."""
    KINETIC = "kinetic"
    LASER = "laser"
    PLASMA = "plasma"
    EXPLOSIVE = "explosive"


@dataclass(frozen=True)
class ShipStats:
    """Core ship defensive stats."""
    hull: float = 100.0
    shield: float = 100.0
    armor: float = 100.0
    # Resistances: 0.0 = no resistance, 1.0 = 100% reduction
    shield_resist: dict = field(default_factory=lambda: {dt: 0.0 for dt in DamageType})
    hull_resist: dict = field(default_factory=lambda: {dt: 0.0 for dt in DamageType})
    armor_resist: dict = field(default_factory=lambda: {dt: 0.0 for dt in DamageType})

    def validate(self) -> None:
        """Validate stats are non-negative and resistances are between 0 and 1."""
        for value in (self.hull, self.shield, self.armor):
            if value < 0:
                raise ValueError("Ship stats cannot be negative")
        for resist_dict in (self.shield_resist, self.hull_resist, self.armor_resist):
            for dt, val in resist_dict.items():
                if not 0.0 <= val <= 1.0:
                    raise ValueError(f"Resistance for {dt} must be in [0,1]")


@dataclass(frozen=True)
class WeaponSpec:
    """Definition of a weapon type."""
    name: str
    damage_type: DamageType
    base_damage: float
    projectile_speed: float  # units per second
    fire_rate: float  # shots per second (not used in this unit)
    max_range: float  # meters
    area_of_effect: float = 0.0  # radius for explosive damage

    def validate(self) -> None:
        if self.base_damage < 0:
            raise ValueError("base_damage cannot be negative")
        if self.projectile_speed <= 0:
            raise ValueError("projectile_speed must be positive")
        if self.fire_rate < 0:
            raise ValueError("fire_rate cannot be negative")
        if self.max_range <= 0:
            raise ValueError("max_range must be positive")
        if self.area_of_effect < 0:
            raise ValueError("area_of_effect cannot be negative")


@dataclass(frozen=True)
class Projectile:
    """A fired projectile in flight."""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    weapon: WeaponSpec
    origin: Tuple[float, float, float]  # (x, y, z)
    velocity: Tuple[float, float, float]  # vector
    time_alive: float = 0.0
    distance_traveled: float = 0.0
    target_id: Optional[str] = None  # for homing weapons, not implemented

    def validate(self) -> None:
        self.weapon.validate()
        if len(self.origin) != 3 or len(self.velocity) != 3:
            raise ValueError("origin and velocity must be 3D vectors")
        # Ensure velocity is non-zero
        if all(v == 0 for v in self.velocity):
            raise ValueError("velocity cannot be zero vector")


@dataclass(frozen=True)
class CombatEvent:
    """An event that triggers damage application."""
    weapon_id: str
    attacker_id: str
    target_id: str
    projectile_id: Optional[str] = None
    hit_position: Optional[Tuple[float, float, float]] = None
    damage: float = 0.0  # final damage after resistances (filled by engine)
    damage_type: Optional[DamageType] = None


@dataclass(frozen=True)
class CombatResult:
    """Result of applying damage to a ship."""
    event: CombatEvent
    target_stats: ShipStats
    damage_dealt: float
    shield_damage: float = 0.0
    hull_damage: float = 0.0
    armor_damage: float = 0.0
    destroyed: bool = False
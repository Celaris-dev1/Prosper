"""Data models for the combat system."""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Optional, Tuple


class DamageType(Enum):
    KINETIC = "kinetic"
    ENERGY = "energy"
    EXPLOSIVE = "explosive"


class DefenseType(Enum):
    SHIELD = "shield"
    ARMOR = "armor"
    HULL = "hull"


class ShipClass(Enum):
    FRIGATE = "frigate"
    DESTROYER = "destroyer"
    CRUISER = "cruiser"
    BATTLESHIP = "battleship"
    CARRIER = "carrier"
    MOTHER_SHIP = "mother_ship"


@dataclass
class ShipStats:
    """Base stats for a ship class."""
    ship_class: ShipClass
    max_shield: float
    max_armor: float
    max_hull: float
    shield_regen: float = 0.0  # per second
    armor_regen: float = 0.0
    hull_regen: float = 0.0
    radius: float = 10.0  # collision radius

    def __post_init__(self):
        # Validate non-negative values
        for field_name in ["max_shield", "max_armor", "max_hull", "shield_regen", "armor_regen", "hull_regen", "radius"]:
            value = getattr(self, field_name)
            if value < 0:
                raise ValueError(f"{field_name} must be non-negative")


@dataclass
class WeaponStats:
    """Stats for a weapon type."""
    name: str
    damage: float
    damage_type: DamageType
    projectile_speed: float  # units per second
    fire_rate: float  # shots per second
    range: float  # maximum engagement range
    projectile_radius: float = 1.0

    def __post_init__(self):
        if self.damage < 0:
            raise ValueError("damage must be non-negative")
        if self.projectile_speed <= 0:
            raise ValueError("projectile_speed must be positive")
        if self.fire_rate <= 0:
            raise ValueError("fire_rate must be positive")
        if self.range <= 0:
            raise ValueError("range must be positive")


@dataclass
class Projectile:
    """A projectile in flight."""
    id: str
    owner_id: str
    weapon_stats: WeaponStats
    position: Tuple[float, float, float]
    velocity: Tuple[float, float, float]
    target_id: Optional[str] = None
    damage: float = 0.0
    damage_type: DamageType = DamageType.KINETIC
    alive: bool = True

    def __post_init__(self):
        if self.damage == 0.0:
            self.damage = self.weapon_stats.damage
        if self.damage_type is None:
            self.damage_type = self.weapon_stats.damage_type


@dataclass
class DamageResult:
    """Result of applying damage to a target."""
    shield_damage: float
    armor_damage: float
    hull_damage: float
    shield_remaining: float
    armor_remaining: float
    hull_remaining: float
    target_destroyed: bool


# Damage multiplier matrix: [damage_type][defense_type]
_DAMAGE_MULTIPLIERS = {
    DamageType.KINETIC: {
        DefenseType.SHIELD: 0.8,
        DefenseType.ARMOR: 1.2,
        DefenseType.HULL: 1.0,
    },
    DamageType.ENERGY: {
        DefenseType.SHIELD: 1.2,
        DefenseType.ARMOR: 0.8,
        DefenseType.HULL: 1.0,
    },
    DamageType.EXPLOSIVE: {
        DefenseType.SHIELD: 1.0,
        DefenseType.ARMOR: 1.0,
        DefenseType.HULL: 1.5,
    },
}


def damage_multiplier(damage_type: DamageType, defense_type: DefenseType) -> float:
    """Return the damage multiplier for a given damage/defense pair."""
    return _DAMAGE_MULTIPLIERS[damage_type][defense_type]
"""
Data models for the combat system.
All models are immutable dataclasses to ensure thread-safety.
"""
from dataclasses import dataclass, field
from typing import Optional, List, Dict, Any
from enum import Enum


class DamageType(str, Enum):
    KINETIC = "kinetic"
    LASER = "laser"
    MISSILE = "missile"
    PLASMA = "plasma"


class WeaponSlot(str, Enum):
    TURRET = "turret"
    FRONT = "front"
    SIDE = "side"


@dataclass(frozen=True)
class Weapon:
    """Weapon configuration."""
    id: str
    name: str
    damage_type: DamageType
    base_damage: float
    fire_rate: float  # shots per second
    projectile_speed: float  # units per second
    range: float
    spread_rad: float = 0.0
    modifier: Dict[DamageType, float] = field(default_factory=dict)

    def damage_against(self, target_damage_type: DamageType) -> float:
        """Return raw damage after applying type modifier."""
        mod = self.modifier.get(target_damage_type, 1.0)
        return self.base_damage * mod


@dataclass(frozen=True)
class ShipState:
    """Current defensive state of a ship."""
    ship_id: str
    shield: float
    armor: float
    hull: float
    max_shield: float
    max_armor: float
    max_hull: float
    position: tuple[float, float, float]
    velocity: tuple[float, float, float]
    radius: float = 20.0  # collision sphere radius


@dataclass(frozen=True)
class DamageResult:
    """Result of applying damage to a ship."""
    ship_id: str
    shield_damage: float
    armor_damage: float
    hull_damage: float
    shield_remaining: float
    armor_remaining: float
    hull_remaining: float
    destroyed: bool
    overkill: float = 0.0  # damage beyond hull

    def to_dict(self) -> Dict[str, Any]:
        return {
            "ship_id": self.ship_id,
            "shield_damage": self.shield_damage,
            "armor_damage": self.armor_damage,
            "hull_damage": self.hull_damage,
            "shield_remaining": self.shield_remaining,
            "armor_remaining": self.armor_remaining,
            "hull_remaining": self.hull_remaining,
            "destroyed": self.destroyed,
            "overkill": self.overkill,
        }
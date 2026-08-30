"""Combat system package for Celaris."""
from .models import (
    DamageType,
    DefenseType,
    ShipClass,
    ShipStats,
    WeaponStats,
    Projectile,
    DamageResult,
    damage_multiplier,
)
from .weapons import Weapon, WEAPON_PRESETS
from .projectiles import ProjectilePhysics, hit_detection
from .damage import apply_damage

__all__ = [
    "DamageType",
    "DefenseType",
    "ShipClass",
    "ShipStats",
    "WeaponStats",
    "Projectile",
    "DamageResult",
    "damage_multiplier",
    "Weapon",
    "WEAPON_PRESETS",
    "ProjectilePhysics",
    "hit_detection",
    "apply_damage",
]
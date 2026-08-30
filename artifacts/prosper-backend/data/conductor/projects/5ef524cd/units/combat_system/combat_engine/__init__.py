"""Combat system package for space_mmo."""
from .models import (
    DamageType,
    ShipStats,
    WeaponSpec,
    Projectile,
    CombatEvent,
    CombatResult,
)
from .damage import DamageModel
from .projectile import simulate_projectile
from .hit_detection import detect_hit
from .combat_service import CombatService

__all__ = [
    "DamageType",
    "ShipStats",
    "WeaponSpec",
    "Projectile",
    "CombatEvent",
    "CombatResult",
    "DamageModel",
    "simulate_projectile",
    "detect_hit",
    "CombatService",
]
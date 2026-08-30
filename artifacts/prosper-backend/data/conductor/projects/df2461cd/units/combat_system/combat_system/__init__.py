"""Combat System package."""
from .models import ShipState, Weapon, DamageResult
from .weapons import WEAPONS
from .damage import apply_damage
from .projectile import Projectile, detect_hit
from .combat_service import CombatService

__all__ = [
    "ShipState",
    "Weapon",
    "DamageResult",
    "WEAPONS",
    "apply_damage",
    "Projectile",
    "detect_hit",
    "CombatService",
]
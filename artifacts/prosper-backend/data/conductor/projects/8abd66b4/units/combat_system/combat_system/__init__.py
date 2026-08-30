"""
Combat System - server-side combat validation and simulation.
"""

from .combat_manager import CombatManager
from .weapons import Weapon, WeaponRegistry
from .projectile import Projectile
from .hit_detection import HitDetector
from .player_state import PlayerState

__all__ = [
    "CombatManager",
    "Weapon",
    "WeaponRegistry",
    "Projectile",
    "HitDetector",
    "PlayerState",
]
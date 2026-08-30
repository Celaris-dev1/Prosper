"""
Combat System for Coop Arena Shooter v5
Server-side combat logic: weapons, projectiles, hit detection, health/shields.
"""

from .combat_manager import CombatManager
from .weapons import Weapon, WeaponRegistry
from .projectiles import Projectile

__all__ = ["CombatManager", "Weapon", "WeaponRegistry", "Projectile"]
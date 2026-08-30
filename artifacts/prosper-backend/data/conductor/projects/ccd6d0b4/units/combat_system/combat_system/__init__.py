"""Combat System package for Nebula Drift.

Provides weapon firing, projectile physics, hit detection, and health/shield
management. This is the server-side validation layer for multiplayer combat.
"""

from .weapons import Weapon, WeaponType, WeaponConfig
from .projectiles import Projectile, ProjectileType
from .hit_detection import (
    circle_collision,
    rect_collision,
    projectile_hits_ship,
    ship_hits_ship,
)

__all__ = [
    "Weapon",
    "WeaponType",
    "WeaponConfig",
    "Projectile",
    "ProjectileType",
    "circle_collision",
    "rect_collision",
    "projectile_hits_ship",
    "ship_hits_ship",
]
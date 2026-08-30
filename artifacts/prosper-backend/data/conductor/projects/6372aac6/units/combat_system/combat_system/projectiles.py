"""Projectile physics and hit detection."""
from __future__ import annotations

import math
from typing import Optional, Tuple

from .models import Projectile, ShipStats


class ProjectilePhysics:
    """Handles movement of projectiles."""

    @staticmethod
    def update(projectile: Projectile, dt: float) -> None:
        """Advance projectile position by dt seconds."""
        if not projectile.alive:
            return
        x, y, z = projectile.position
        vx, vy, vz = projectile.velocity
        projectile.position = (x + vx * dt, y + vy * dt, z + vz * dt)

    @staticmethod
    def distance(projectile: Projectile, target_position: Tuple[float, float, float]) -> float:
        """Distance from projectile to a point."""
        dx = projectile.position[0] - target_position[0]
        dy = projectile.position[1] - target_position[1]
        dz = projectile.position[2] - target_position[2]
        return math.sqrt(dx * dx + dy * dy + dz * dz)


def hit_detection(
    projectile: Projectile,
    target_position: Tuple[float, float, float],
    target_radius: float,
) -> bool:
    """
    Check if projectile has reached the target's collision sphere.
    Uses a simple distance check.
    """
    if not projectile.alive:
        return False
    dist = ProjectilePhysics.distance(projectile, target_position)
    return dist <= target_radius + projectile.weapon_stats.projectile_radius
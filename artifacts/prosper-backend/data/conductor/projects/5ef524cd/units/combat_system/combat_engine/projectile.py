"""Projectile simulation and lifecycle."""
from __future__ import annotations

import math
from typing import Tuple
from .models import Projectile, WeaponSpec


def simulate_projectile(
    projectile: Projectile,
    delta_time: float,
) -> Projectile:
    """
    Advance projectile position by delta_time seconds.
    Returns a new Projectile with updated time_alive and distance_traveled.
    """
    if delta_time < 0:
        raise ValueError("delta_time cannot be negative")
    projectile.validate()

    speed = math.sqrt(
        projectile.velocity[0] ** 2
        + projectile.velocity[1] ** 2
        + projectile.velocity[2] ** 2
    )
    if speed == 0:
        raise ValueError("Projectile has zero speed")

    # Distance traveled this tick
    distance = speed * delta_time
    # Update position (we don't store position, only origin and velocity; we track distance)
    new_time = projectile.time_alive + delta_time
    new_distance = projectile.distance_traveled + distance

    # Return new projectile with updated time and distance
    return Projectile(
        id=projectile.id,
        weapon=projectile.weapon,
        origin=projectile.origin,
        velocity=projectile.velocity,
        time_alive=new_time,
        distance_traveled=new_distance,
        target_id=projectile.target_id,
    )


def is_out_of_range(projectile: Projectile, max_range: float) -> bool:
    """Check if projectile has traveled beyond max range."""
    return projectile.distance_traveled >= max_range
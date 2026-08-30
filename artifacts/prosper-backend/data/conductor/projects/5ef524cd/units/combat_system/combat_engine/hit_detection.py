"""Hit detection using distance-based sphere check."""
from __future__ import annotations

from typing import Tuple, Optional
from .models import Projectile, ShipStats
from .projectile import simulate_projectile, is_out_of_range


def detect_hit(
    projectile: Projectile,
    target_position: Tuple[float, float, float],
    target_radius: float,
    delta_time: float,
) -> Tuple[bool, Optional[Tuple[float, float, float]]]:
    """
    Determine if the projectile hits the target during this time step.
    Uses linear interpolation between previous and current position.
    Returns (hit, hit_position).
    """
    if target_radius <= 0:
        raise ValueError("target_radius must be positive")
    if len(target_position) != 3:
        raise ValueError("target_position must be 3D")

    # Simulate to get new projectile state
    new_proj = simulate_projectile(projectile, delta_time)

    # If out of range, no hit
    if is_out_of_range(new_proj, projectile.weapon.max_range):
        return False, None

    # Compute start and end points of projectile travel this tick
    start = projectile.origin
    # Velocity direction normalized
    speed = (
        projectile.velocity[0] ** 2
        + projectile.velocity[1] ** 2
        + projectile.velocity[2] ** 2
    ) ** 0.5
    if speed == 0:
        return False, None
    dir_vec = (
        projectile.velocity[0] / speed,
        projectile.velocity[1] / speed,
        projectile.velocity[2] / speed,
    )
    distance_traveled = new_proj.distance_traveled - projectile.distance_traveled
    end = (
        start[0] + dir_vec[0] * distance_traveled,
        start[1] + dir_vec[1] * distance_traveled,
        start[2] + dir_vec[2] * distance_traveled,
    )

    # Sphere-line intersection (simplified: check closest point on segment to target)
    # Vector from start to target
    to_target = (
        target_position[0] - start[0],
        target_position[1] - start[1],
        target_position[2] - start[2],
    )
    # Segment vector
    seg = (
        end[0] - start[0],
        end[1] - start[1],
        end[2] - start[2],
    )
    seg_len_sq = seg[0] ** 2 + seg[1] ** 2 + seg[2] ** 2
    if seg_len_sq == 0:
        # No movement; check if start is within radius
        dist_sq = to_target[0] ** 2 + to_target[1] ** 2 + to_target[2] ** 2
        if dist_sq <= target_radius ** 2:
            return True, start
        return False, None

    # Projection parameter t
    t = (
        to_target[0] * seg[0] + to_target[1] * seg[1] + to_target[2] * seg[2]
    ) / seg_len_sq
    if t < 0:
        closest = start
    elif t > 1:
        closest = end
    else:
        closest = (
            start[0] + t * seg[0],
            start[1] + t * seg[1],
            start[2] + t * seg[2],
        )
    dist_sq = (
        (closest[0] - target_position[0]) ** 2
        + (closest[1] - target_position[1]) ** 2
        + (closest[2] - target_position[2]) ** 2
    )
    if dist_sq <= target_radius ** 2:
        return True, closest
    return False, None
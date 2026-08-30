import math
from typing import Any

def check_collision(projectile: Any, target: Any) -> bool:
    """
    Simple circle-based collision detection between a projectile and a target.

    Args:
        projectile: Object with x, y attributes (position).
        target: Object with x, y and a collision radius (attribute 'radius' or default 16).

    Returns:
        True if the projectile is within the target's collision radius.
    """
    # Input validation
    if not hasattr(projectile, "x") or not hasattr(projectile, "y"):
        raise AttributeError("Projectile must have x and y attributes")
    if not hasattr(target, "x") or not hasattr(target, "y"):
        raise AttributeError("Target must have x and y attributes")

    # Get target radius (default 16 units)
    radius = getattr(target, "radius", 16)

    dx = projectile.x - target.x
    dy = projectile.y - target.y
    dist = math.hypot(dx, dy)
    return dist <= radius
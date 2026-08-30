"""Collision detection utilities for combat."""

from __future__ import annotations

import math
from typing import Protocol

from .projectiles import Projectile


class ShipLike(Protocol):
    """Minimal interface for a ship that can be hit."""

    x: float
    y: float
    radius: float


def circle_collision(
    x1: float, y1: float, r1: float,
    x2: float, y2: float, r2: float,
) -> bool:
    """Check if two circles overlap."""
    dx = x2 - x1
    dy = y2 - y1
    dist_sq = dx * dx + dy * dy
    radius_sum = r1 + r2
    return dist_sq <= radius_sum * radius_sum


def rect_collision(
    x: float, y: float, radius: float,
    rect_x: float, rect_y: float, rect_w: float, rect_h: float,
) -> bool:
    """Check if a circle overlaps an axis-aligned rectangle."""
    closest_x = max(rect_x, min(x, rect_x + rect_w))
    closest_y = max(rect_y, min(y, rect_y + rect_h))
    dx = x - closest_x
    dy = y - closest_y
    return (dx * dx + dy * dy) <= (radius * radius)


def projectile_hits_ship(projectile: Projectile, ship: ShipLike) -> bool:
    """Check if a projectile collides with a ship."""
    return circle_collision(
        projectile.x, projectile.y, projectile.radius,
        ship.x, ship.y, ship.radius,
    )


def ship_hits_ship(ship_a: ShipLike, ship_b: ShipLike) -> bool:
    """Check if two ships collide."""
    return circle_collision(
        ship_a.x, ship_a.y, ship_a.radius,
        ship_b.x, ship_b.y, ship_b.radius,
    )
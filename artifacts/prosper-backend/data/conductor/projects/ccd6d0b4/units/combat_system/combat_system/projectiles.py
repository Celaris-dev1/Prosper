"""Projectile physics and lifecycle."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Optional


class ProjectileType(Enum):
    LASER = "laser"
    PLASMA = "plasma"
    MISSILE = "missile"


@dataclass
class Projectile:
    """A moving projectile with position, velocity, and damage."""

    x: float
    y: float
    vx: float
    vy: float
    damage: float
    radius: float
    lifetime: float  # seconds remaining
    projectile_type: ProjectileType
    owner_id: Optional[str] = None  # who fired it (for multiplayer validation)

    def __post_init__(self) -> None:
        if self.damage < 0:
            raise ValueError("damage cannot be negative")
        if self.radius <= 0:
            raise ValueError("radius must be positive")
        if self.lifetime < 0:
            raise ValueError("lifetime cannot be negative")

    def update(self, dt: float) -> None:
        """Advance projectile position and reduce lifetime."""
        if dt <= 0:
            return
        self.x += self.vx * dt
        self.y += self.vy * dt
        self.lifetime -= dt

    @property
    def is_alive(self) -> bool:
        return self.lifetime > 0

    def to_dict(self) -> dict:
        """Serialize for network transmission."""
        return {
            "x": self.x,
            "y": self.y,
            "vx": self.vx,
            "vy": self.vy,
            "damage": self.damage,
            "radius": self.radius,
            "lifetime": self.lifetime,
            "projectile_type": self.projectile_type.value,
            "owner_id": self.owner_id,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Projectile":
        """Deserialize from network data."""
        return cls(
            x=data["x"],
            y=data["y"],
            vx=data["vx"],
            vy=data["vy"],
            damage=data["damage"],
            radius=data["radius"],
            lifetime=data["lifetime"],
            projectile_type=ProjectileType(data["projectile_type"]),
            owner_id=data.get("owner_id"),
        )
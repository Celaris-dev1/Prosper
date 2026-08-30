"""Projectile physics for Storm Riders combat system."""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Tuple

Vector3 = Tuple[float, float, float]


@dataclass
class Projectile:
    """A moving projectile with position, velocity, and damage."""
    owner_id: str
    position: Vector3
    velocity: Vector3
    damage: float
    radius: float = 0.1
    lifespan: float = 5.0
    alive: bool = True
    age: float = 0.0

    def update(self, dt: float) -> None:
        """Advance projectile position and age."""
        if not self.alive:
            return
        self.age += dt
        if self.age >= self.lifespan:
            self.alive = False
            return
        self.position = (
            self.position[0] + self.velocity[0] * dt,
            self.position[1] + self.velocity[1] * dt,
            self.position[2] + self.velocity[2] * dt,
        )

    def distance_to(self, point: Vector3) -> float:
        """Euclidean distance from projectile center to point."""
        return math.sqrt(
            (self.position[0] - point[0]) ** 2
            + (self.position[1] - point[1]) ** 2
            + (self.position[2] - point[2]) ** 2
        )
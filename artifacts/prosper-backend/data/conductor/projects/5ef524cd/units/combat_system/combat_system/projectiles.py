import math
from dataclasses import dataclass
from typing import Tuple, Optional
from .weapons import WeaponType

@dataclass
class Projectile:
    id: int
    owner_id: int
    weapon_type: WeaponType
    position: Tuple[float, float, float]  # (x, y, z)
    velocity: Tuple[float, float, float]  # (vx, vy, vz)
    damage: float
    range: float
    traveled_distance: float = 0.0
    active: bool = True

    def update(self, dt: float):
        if not self.active:
            return
        # Move projectile
        self.position = (
            self.position[0] + self.velocity[0] * dt,
            self.position[1] + self.velocity[1] * dt,
            self.position[2] + self.velocity[2] * dt,
        )
        # Update traveled distance
        speed = math.sqrt(sum(v*v for v in self.velocity))
        self.traveled_distance += speed * dt
        if self.traveled_distance >= self.range:
            self.active = False

    def distance_to(self, point: Tuple[float, float, float]) -> float:
        return math.sqrt(sum((a-b)**2 for a,b in zip(self.position, point)))

    def check_collision(self, target_position: Tuple[float, float, float], target_radius: float) -> bool:
        return self.distance_to(target_position) <= target_radius
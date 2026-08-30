import math
from typing import Tuple, Optional
from .models import Weapon, Defense, DamageResult
from .damage import calculate_damage

class Projectile:
    def __init__(self, weapon: Weapon, origin: Tuple[float, float, float], direction: Tuple[float, float, float], target_id: Optional[str] = None):
        self.weapon = weapon
        self.position = list(origin)
        self.direction = self._normalize(direction)
        self.speed = weapon.projectile_speed
        self.target_id = target_id
        self.alive = True
        self.distance_traveled = 0.0

    def _normalize(self, v):
        length = math.sqrt(sum(c*c for c in v))
        if length == 0:
            return [0, 0, 0]
        return [c / length for c in v]

    def update(self, dt: float):
        if not self.alive:
            return
        # Move projectile
        for i in range(3):
            self.position[i] += self.direction[i] * self.speed * dt
        self.distance_traveled += self.speed * dt
        # Check if out of range
        if self.distance_traveled > self.weapon.range:
            self.alive = False

    def check_hit(self, target_position: Tuple[float, float, float], target_radius: float) -> bool:
        if not self.alive:
            return False
        # Simple distance check
        dx = self.position[0] - target_position[0]
        dy = self.position[1] - target_position[1]
        dz = self.position[2] - target_position[2]
        dist = math.sqrt(dx*dx + dy*dy + dz*dz)
        return dist <= target_radius

    def on_hit(self, target_defense: Defense) -> DamageResult:
        self.alive = False
        return calculate_damage(self.weapon, target_defense)
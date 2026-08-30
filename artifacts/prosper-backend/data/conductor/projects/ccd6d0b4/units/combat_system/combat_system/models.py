from dataclasses import dataclass, field
from typing import List, Optional
import math

@dataclass
class Vector2:
    x: float
    y: float

    def __add__(self, other):
        return Vector2(self.x + other.x, self.y + other.y)

    def __sub__(self, other):
        return Vector2(self.x - other.x, self.y - other.y)

    def __mul__(self, scalar):
        return Vector2(self.x * scalar, self.y * scalar)

    def length(self):
        return math.hypot(self.x, self.y)

    def normalize(self):
        l = self.length()
        if l == 0:
            return Vector2(0, 0)
        return Vector2(self.x / l, self.y / l)

    def distance(self, other):
        return (self - other).length()

@dataclass
class ShipState:
    id: str
    position: Vector2
    velocity: Vector2
    heading: float  # radians
    radius: float = 20.0
    health: float = 100.0
    shield: float = 50.0
    max_health: float = 100.0
    max_shield: float = 50.0
    shield_regen_rate: float = 5.0  # per second
    shield_regen_delay: float = 2.0  # seconds after damage
    last_damage_time: float = 0.0
    weapons: List[str] = field(default_factory=list)  # weapon ids

@dataclass
class WeaponSpec:
    id: str
    name: str
    damage: float
    fire_rate: float  # shots per second
    projectile_speed: float
    projectile_lifetime: float
    projectile_size: float  # radius for collision
    spread: float = 0.0  # radians
    ammo: Optional[int] = None  # None for infinite
    cooldown: float = 0.0  # seconds between shots (if different from 1/fire_rate)

@dataclass
class Projectile:
    id: str
    owner_id: str
    weapon_id: str
    position: Vector2
    velocity: Vector2
    damage: float
    radius: float
    lifetime: float
    age: float = 0.0
    active: bool = True

@dataclass
class HitResult:
    hit: bool
    target_id: Optional[str] = None
    damage: float = 0.0
    position: Optional[Vector2] = None

@dataclass
class DamageEvent:
    target_id: str
    source_id: str
    damage: float
    timestamp: float
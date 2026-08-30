"""
Weapon definitions and registry.
Each weapon has fire rate, damage, projectile speed, range, ammo capacity, reload time.
"""

from dataclasses import dataclass, field
from typing import Dict, Optional
import time


@dataclass
class Weapon:
    id: str
    name: str
    damage: float
    fire_rate: float  # shots per second
    projectile_speed: float
    range: float
    ammo_capacity: int
    reload_time: float  # seconds
    spread: float  # radians
    # Internal state
    _last_fire_time: float = 0.0
    _ammo: int = 0
    _reloading_until: float = 0.0

    def __post_init__(self):
        self._ammo = self.ammo_capacity

    def can_fire(self, now: float) -> bool:
        """Check if weapon can fire (cooldown and ammo)."""
        if now < self._last_fire_time + 1.0 / self.fire_rate:
            return False
        if now < self._reloading_until:
            return False
        if self._ammo <= 0:
            return False
        return True

    def fire(self, now: float) -> bool:
        """Attempt to fire, decrement ammo, set cooldown."""
        if not self.can_fire(now):
            return False
        self._last_fire_time = now
        self._ammo -= 1
        return True

    def start_reload(self, now: float) -> bool:
        """Start reloading if not already and mag not full."""
        if self._ammo == self.ammo_capacity:
            return False
        if now < self._reloading_until:
            return False
        self._reloading_until = now + self.reload_time
        return True

    def update_reload(self, now: float) -> None:
        """Complete reload if timer elapsed."""
        if now >= self._reloading_until and self._ammo < self.ammo_capacity:
            self._ammo = self.ammo_capacity
            self._reloading_until = 0.0

    def get_ammo(self) -> int:
        return self._ammo

    def to_dict(self) -> Dict:
        return {
            "id": self.id,
            "name": self.name,
            "damage": self.damage,
            "fire_rate": self.fire_rate,
            "projectile_speed": self.projectile_speed,
            "range": self.range,
            "ammo_capacity": self.ammo_capacity,
            "reload_time": self.reload_time,
            "spread": self.spread,
        }


class WeaponRegistry:
    """Registry of all available weapons."""
    _weapons: Dict[str, Weapon] = {}

    @classmethod
    def register(cls, weapon: Weapon) -> None:
        if weapon.id in cls._weapons:
            raise ValueError(f"Weapon ID '{weapon.id}' already registered")
        cls._weapons[weapon.id] = weapon

    @classmethod
    def get(cls, weapon_id: str) -> Optional[Weapon]:
        """Return a deep copy to avoid shared state."""
        original = cls._weapons.get(weapon_id)
        if original is None:
            return None
        return Weapon(**original.to_dict())

    @classmethod
    def init_defaults(cls) -> None:
        """Register default weapons (placeholder stats)."""
        cls.register(Weapon(
            id="pistol",
            name="Pistol",
            damage=10.0,
            fire_rate=5.0,
            projectile_speed=30.0,
            range=40.0,
            ammo_capacity=12,
            reload_time=1.5,
            spread=0.02,
        ))
        cls.register(Weapon(
            id="rifle",
            name="Assault Rifle",
            damage=15.0,
            fire_rate=10.0,
            projectile_speed=50.0,
            range=60.0,
            ammo_capacity=30,
            reload_time=2.0,
            spread=0.01,
        ))
        cls.register(Weapon(
            id="shotgun",
            name="Shotgun",
            damage=8.0,  # per pellet
            fire_rate=1.0,
            projectile_speed=25.0,
            range=15.0,
            ammo_capacity=6,
            reload_time=3.0,
            spread=0.1,
        ))
        cls.register(Weapon(
            id="sniper",
            name="Sniper Rifle",
            damage=50.0,
            fire_rate=0.5,
            projectile_speed=100.0,
            range=100.0,
            ammo_capacity=5,
            reload_time=2.5,
            spread=0.0,
        ))
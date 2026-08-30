"""
Weapon definitions and registry.
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Dict, Optional

class WeaponError(Exception):
    """Base weapon exception."""

class WeaponNotFoundError(WeaponError):
    """Raised when a weapon ID does not exist."""

@dataclass(frozen=True)
class Weapon:
    """
    Immutable weapon configuration.
    All values are validated at creation; no runtime mutation.
    """
    id: str
    name: str
    damage: float
    fire_rate: float  # rounds per second
    projectile_speed: float  # units per second
    max_range: float  # maximum travel distance
    max_ammo: int
    reload_time: float  # seconds

    def __post_init__(self) -> None:
        if not self.id or not self.id.strip():
            raise ValueError("Weapon ID cannot be empty")
        if not self.name or not self.name.strip():
            raise ValueError("Weapon name cannot be empty")
        if self.damage <= 0:
            raise ValueError("Damage must be positive")
        if self.fire_rate <= 0:
            raise ValueError("Fire rate must be positive")
        if self.projectile_speed <= 0:
            raise ValueError("Projectile speed must be positive")
        if self.max_range <= 0:
            raise ValueError("Max range must be positive")
        if self.max_ammo <= 0:
            raise ValueError("Max ammo must be positive")
        if self.reload_time < 0:
            raise ValueError("Reload time cannot be negative")

class WeaponRegistry:
    """
    Holds all available weapons.
    Thread-safe via GIL; no external locking needed for reads.
    """
    _weapons: Dict[str, Weapon] = {}

    @classmethod
    def register(cls, weapon: Weapon) -> None:
        """Add a weapon to the registry."""
        if not isinstance(weapon, Weapon):
            raise TypeError("Expected Weapon instance")
        cls._weapons[weapon.id] = weapon

    @classmethod
    def get(cls, weapon_id: str) -> Weapon:
        """Retrieve a weapon by ID."""
        weapon = cls._weapons.get(weapon_id)
        if weapon is None:
            raise WeaponNotFoundError(f"Weapon '{weapon_id}' not found")
        return weapon

    @classmethod
    def all(cls) -> Dict[str, Weapon]:
        """Return a copy of the registry."""
        return dict(cls._weapons)

# Register default weapons (example set)
def _register_defaults() -> None:
    WeaponRegistry.register(Weapon(
        id="rifle",
        name="Assault Rifle",
        damage=12.0,
        fire_rate=8.0,
        projectile_speed=120.0,
        max_range=200.0,
        max_ammo=30,
        reload_time=2.0,
    ))
    WeaponRegistry.register(Weapon(
        id="shotgun",
        name="Pump Shotgun",
        damage=8.0,  # per pellet, 8 pellets
        fire_rate=1.2,
        projectile_speed=90.0,
        max_range=50.0,
        max_ammo=6,
        reload_time=2.5,
    ))

_register_defaults()
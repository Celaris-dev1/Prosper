"""
Weapon definitions for the combat system.
In a real project these would come from a config/database.
"""
from .models import Weapon, DamageType

WEAPONS = {
    "laser_cannon": Weapon(
        id="laser_cannon",
        name="Laser Cannon",
        damage_type=DamageType.LASER,
        base_damage=50.0,
        fire_rate=2.0,
        projectile_speed=500.0,
        range=800.0,
        spread_rad=0.02,
        modifier={
            DamageType.LASER: 0.8,      # laser vs laser: reduced
            DamageType.PLASMA: 1.2,     # laser vs plasma: bonus
        }
    ),
    "kinetic_railgun": Weapon(
        id="kinetic_railgun",
        name="Kinetic Railgun",
        damage_type=DamageType.KINETIC,
        base_damage=70.0,
        fire_rate=0.8,
        projectile_speed=300.0,
        range=1000.0,
        spread_rad=0.01,
        modifier={
            DamageType.KINETIC: 1.0,
            DamageType.ARMOR: 1.5,      # kinetic vs armor: bonus
        }
    ),
    "missile_launcher": Weapon(
        id="missile_launcher",
        name="Missile Launcher",
        damage_type=DamageType.MISSILE,
        base_damage=120.0,
        fire_rate=0.2,
        projectile_speed=150.0,
        range=1200.0,
        spread_rad=0.0,
        modifier={
            DamageType.MISSILE: 1.0,
            DamageType.SHIELD: 0.7,     # missiles vs shield: reduced
        }
    ),
    "plasma_cannon": Weapon(
        id="plasma_cannon",
        name="Plasma Cannon",
        damage_type=DamageType.PLASMA,
        base_damage=90.0,
        fire_rate=1.0,
        projectile_speed=400.0,
        range=900.0,
        spread_rad=0.03,
        modifier={
            DamageType.PLASMA: 1.0,
            DamageType.ARMOR: 0.8,      # plasma vs armor: reduced
        }
    ),
}

def get_weapon(weapon_id: str) -> Weapon:
    """Retrieve weapon by ID, raising KeyError if not found."""
    if weapon_id not in WEAPONS:
        raise KeyError(f"Weapon '{weapon_id}' not found")
    return WEAPONS[weapon_id]
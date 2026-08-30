from dataclasses import dataclass

@dataclass(frozen=True)
class WeaponConfig:
    name: str
    damage: float
    fire_rate: float  # shots per second
    projectile_speed: float  # units per second
    range: float  # max range in units
    projectile_type: str  # 'laser', 'kinetic', 'missile'
    energy_cost: float = 0.0
    shield_damage_multiplier: float = 1.0
    hull_damage_multiplier: float = 1.0
    armor_damage_multiplier: float = 1.0

DEFAULT_WEAPONS = {
    "laser": WeaponConfig(
        name="Laser",
        damage=10.0,
        fire_rate=5.0,
        projectile_speed=500.0,
        range=1000.0,
        projectile_type="laser",
        energy_cost=5.0,
        shield_damage_multiplier=1.2,
        hull_damage_multiplier=0.8,
        armor_damage_multiplier=1.0,
    ),
    "kinetic": WeaponConfig(
        name="Kinetic Cannon",
        damage=15.0,
        fire_rate=2.0,
        projectile_speed=300.0,
        range=800.0,
        projectile_type="kinetic",
        energy_cost=2.0,
        shield_damage_multiplier=0.8,
        hull_damage_multiplier=1.2,
        armor_damage_multiplier=1.0,
    ),
    "missile": WeaponConfig(
        name="Missile Launcher",
        damage=30.0,
        fire_rate=0.5,
        projectile_speed=150.0,
        range=1500.0,
        projectile_type="missile",
        energy_cost=10.0,
        shield_damage_multiplier=1.0,
        hull_damage_multiplier=1.0,
        armor_damage_multiplier=1.0,
    ),
}
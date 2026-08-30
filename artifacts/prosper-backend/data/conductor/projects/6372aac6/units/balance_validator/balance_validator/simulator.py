"""Core Monte Carlo combat simulation engine for Celaris.

Implements the damage triad (Kinetic/Energy/Explosive vs Shields/Armor/Hull)
with configurable weapons, ships, and deterministic randomness.
"""

from __future__ import annotations

import random
from dataclasses import dataclass, field
from enum import Enum
from typing import Optional


class DamageType(Enum):
    KINETIC = "kinetic"
    ENERGY = "energy"
    EXPLOSIVE = "explosive"


class DefenseType(Enum):
    SHIELD = "shield"
    ARMOR = "armor"
    HULL = "hull"


# Damage multipliers: [damage_type][defense_type] -> multiplier
# Kinetic: strong vs armor, weak vs shield
# Energy: strong vs shield, weak vs armor
# Explosive: strong vs hull, moderate vs others
DAMAGE_MULTIPLIERS = {
    DamageType.KINETIC: {
        DefenseType.SHIELD: 0.7,
        DefenseType.ARMOR: 1.3,
        DefenseType.HULL: 1.0,
    },
    DamageType.ENERGY: {
        DefenseType.SHIELD: 1.3,
        DefenseType.ARMOR: 0.7,
        DefenseType.HULL: 1.0,
    },
    DamageType.EXPLOSIVE: {
        DefenseType.SHIELD: 1.0,
        DefenseType.ARMOR: 1.0,
        DefenseType.HULL: 1.5,
    },
}


@dataclass
class Weapon:
    """A ship weapon with damage type, base damage, accuracy, and fire rate."""

    name: str
    damage_type: DamageType
    base_damage: float
    accuracy: float  # 0.0 to 1.0
    fire_rate: float  # shots per second

    def __post_init__(self) -> None:
        if not 0.0 <= self.accuracy <= 1.0:
            raise ValueError("Accuracy must be between 0 and 1")
        if self.base_damage <= 0:
            raise ValueError("Base damage must be positive")
        if self.fire_rate <= 0:
            raise ValueError("Fire rate must be positive")


@dataclass
class Ship:
    """A ship with hull, shield, armor, and a list of weapons."""

    name: str
    hull_points: float
    shield_points: float
    armor_points: float
    weapons: list[Weapon] = field(default_factory=list)

    def __post_init__(self) -> None:
        if self.hull_points <= 0:
            raise ValueError("Hull points must be positive")
        if self.shield_points < 0:
            raise ValueError("Shield points cannot be negative")
        if self.armor_points < 0:
            raise ValueError("Armor points cannot be negative")
        if not self.weapons:
            raise ValueError("Ship must have at least one weapon")


@dataclass
class CombatResult:
    """Result of a single combat simulation."""

    winner: Optional[Ship]  # None if draw (timeout)
    loser: Optional[Ship]
    time_to_kill: float  # seconds, or max_time if timeout
    damage_dealt_to_winner: float
    damage_dealt_to_loser: float
    rounds_fired: int


def default_weapon(
    name: str = "Standard Cannon",
    damage_type: DamageType = DamageType.KINETIC,
    base_damage: float = 10.0,
    accuracy: float = 0.8,
    fire_rate: float = 2.0,
) -> Weapon:
    """Create a weapon with sensible defaults."""
    return Weapon(name, damage_type, base_damage, accuracy, fire_rate)


def default_ship(
    name: str = "Test Ship",
    hull_points: float = 100.0,
    shield_points: float = 50.0,
    armor_points: float = 30.0,
    weapons: Optional[list[Weapon]] = None,
) -> Ship:
    """Create a ship with sensible defaults and one default weapon if none given."""
    if weapons is None:
        weapons = [default_weapon()]
    return Ship(name, hull_points, shield_points, armor_points, weapons)


def _apply_damage(
    ship: Ship,
    raw_damage: float,
    damage_type: DamageType,
) -> float:
    """Apply damage to a ship's defenses in order: shield -> armor -> hull.

    Returns the actual damage dealt (after multipliers).
    """
    # Determine multiplier based on the first active defense layer.
    if ship.shield_points > 0:
        defense = DefenseType.SHIELD
    elif ship.armor_points > 0:
        defense = DefenseType.ARMOR
    else:
        defense = DefenseType.HULL

    multiplier = DAMAGE_MULTIPLIERS[damage_type][defense]
    effective_damage = raw_damage * multiplier

    # Apply to the active layer.
    if defense == DefenseType.SHIELD:
        absorbed = min(ship.shield_points, effective_damage)
        ship.shield_points -= absorbed
        remaining = effective_damage - absorbed
        if remaining > 0:
            # Overflow to armor, then hull.
            if ship.armor_points > 0:
                armor_absorbed = min(ship.armor_points, remaining)
                ship.armor_points -= armor_absorbed
                remaining -= armor_absorbed
            if remaining > 0:
                ship.hull_points -= remaining
    elif defense == DefenseType.ARMOR:
        absorbed = min(ship.armor_points, effective_damage)
        ship.armor_points -= absorbed
        remaining = effective_damage - absorbed
        if remaining > 0:
            ship.hull_points -= remaining
    else:  # HULL
        ship.hull_points -= effective_damage

    return effective_damage


def simulate_combat(
    ship_a: Ship,
    ship_b: Ship,
    max_time: float = 300.0,
    seed: Optional[int] = None,
) -> CombatResult:
    """Simulate a battle between two ships.

    Uses discrete time steps of 0.1 seconds. Each ship fires its weapons
    according to fire rate. The simulation ends when one ship's hull reaches 0
    or max_time is reached.

    Args:
        ship_a: First ship.
        ship_b: Second ship.
        max_time: Maximum simulation time in seconds.
        seed: Random seed for reproducibility.

    Returns:
        CombatResult with winner/loser and timing info.
    """
    if max_time <= 0:
        raise ValueError("max_time must be positive")

    rng = random.Random(seed)
    time_step = 0.1  # seconds
    current_time = 0.0
    rounds_fired = 0

    # Work on copies to avoid mutating the original ships.
    a = Ship(
        ship_a.name,
        ship_a.hull_points,
        ship_a.shield_points,
        ship_a.armor_points,
        ship_a.weapons,
    )
    b = Ship(
        ship_b.name,
        ship_b.hull_points,
        ship_b.shield_points,
        ship_b.armor_points,
        ship_b.weapons,
    )

    # Track damage dealt for result.
    damage_to_a = 0.0
    damage_to_b = 0.0

    while current_time < max_time:
        # Ship A fires
        for weapon in a.weapons:
            # Fire if the time step aligns with fire rate.
            # We use a simple accumulator: each weapon fires every 1/fire_rate seconds.
            # We'll check if current_time is a multiple of the fire interval.
            interval = 1.0 / weapon.fire_rate
            # Use a small epsilon to avoid floating point issues.
            if abs((current_time % interval) - 0.0) < 1e-9 or current_time == 0.0:
                if rng.random() <= weapon.accuracy:
                    damage = _apply_damage(b, weapon.base_damage, weapon.damage_type)
                    damage_to_b += damage
                    rounds_fired += 1
                    if b.hull_points <= 0:
                        return CombatResult(
                            winner=a,
                            loser=b,
                            time_to_kill=current_time,
                            damage_dealt_to_winner=damage_to_b,
                            damage_dealt_to_loser=damage_to_a,
                            rounds_fired=rounds_fired,
                        )

        # Ship B fires
        for weapon in b.weapons:
            interval = 1.0 / weapon.fire_rate
            if abs((current_time % interval) - 0.0) < 1e-9 or current_time == 0.0:
                if rng.random() <= weapon.accuracy:
                    damage = _apply_damage(a, weapon.base_damage, weapon.damage_type)
                    damage_to_a += damage
                    rounds_fired += 1
                    if a.hull_points <= 0:
                        return CombatResult(
                            winner=b,
                            loser=a,
                            time_to_kill=current_time,
                            damage_dealt_to_winner=damage_to_a,
                            damage_dealt_to_loser=damage_to_b,
                            rounds_fired=rounds_fired,
                        )

        current_time += time_step

    # Timeout: no winner
    return CombatResult(
        winner=None,
        loser=None,
        time_to_kill=max_time,
        damage_dealt_to_winner=damage_to_b,
        damage_dealt_to_loser=damage_to_a,
        rounds_fired=rounds_fired,
    )
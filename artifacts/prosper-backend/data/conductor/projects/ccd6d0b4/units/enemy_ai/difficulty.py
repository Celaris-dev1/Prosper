"""
Difficulty scaling for enemy attributes.
"""
from __future__ import annotations

from dataclasses import dataclass


@dataclass
class Difficulty:
    """
    Holds difficulty parameters and provides scaling methods.

    Attributes:
        level: Current difficulty level (1 = easiest).
        health_multiplier: Multiplier for enemy health.
        speed_multiplier: Multiplier for enemy speed.
        spawn_rate_multiplier: Multiplier for spawn rate (used by EnemyAI).
        damage_multiplier: Multiplier for enemy damage.
    """

    level: int = 1
    health_multiplier: float = 1.0
    speed_multiplier: float = 1.0
    spawn_rate_multiplier: float = 1.0
    damage_multiplier: float = 1.0

    def __post_init__(self) -> None:
        # Validate inputs
        if self.level < 1:
            raise ValueError("level must be >= 1")
        if self.health_multiplier <= 0:
            raise ValueError("health_multiplier must be > 0")
        if self.speed_multiplier <= 0:
            raise ValueError("speed_multiplier must be > 0")
        if self.spawn_rate_multiplier <= 0:
            raise ValueError("spawn_rate_multiplier must be > 0")
        if self.damage_multiplier <= 0:
            raise ValueError("damage_multiplier must be > 0")

    def scale_health(self, base_health: float) -> float:
        """Scale base health by level and multiplier."""
        return base_health * self.health_multiplier * (1 + (self.level - 1) * 0.1)

    def scale_speed(self, base_speed: float) -> float:
        """Scale base speed by level and multiplier."""
        return base_speed * self.speed_multiplier * (1 + (self.level - 1) * 0.05)

    def scale_damage(self, base_damage: float) -> float:
        """Scale base damage by level and multiplier."""
        return base_damage * self.damage_multiplier * (1 + (self.level - 1) * 0.08)

    def scale_spawn_rate(self, base_rate: float) -> float:
        """Scale spawn rate (higher level = more frequent spawns)."""
        return base_rate * self.spawn_rate_multiplier * (1 + (self.level - 1) * 0.15)
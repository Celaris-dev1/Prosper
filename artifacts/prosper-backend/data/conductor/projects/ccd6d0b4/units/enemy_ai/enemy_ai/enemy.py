"""
Enemy class for Nebula Drift.
Represents a single enemy ship with state, health, and movement.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum, auto
from typing import Optional, Tuple


class EnemyState(Enum):
    """Possible states for an enemy."""
    PATROL = auto()
    AGGRO = auto()
    ATTACK = auto()
    DEAD = auto()


@dataclass
class Enemy:
    """
    Base enemy entity.

    Attributes:
        enemy_id: Unique identifier.
        position: (x, y) coordinates.
        velocity: (vx, vy) movement vector.
        health: Current health.
        max_health: Maximum health.
        state: Current AI state.
        aggro_radius: Distance at which enemy becomes aggressive.
        attack_range: Distance at which enemy can attack.
        damage: Damage dealt per attack.
        speed: Movement speed.
        type: Enemy type (e.g., "fighter", "boss").
    """
    enemy_id: int
    position: Tuple[float, float] = (0.0, 0.0)
    velocity: Tuple[float, float] = (0.0, 0.0)
    health: float = 100.0
    max_health: float = 100.0
    state: EnemyState = EnemyState.PATROL
    aggro_radius: float = 200.0
    attack_range: float = 50.0
    damage: float = 10.0
    speed: float = 50.0
    type: str = "fighter"

    def __post_init__(self) -> None:
        """Validate inputs and set initial state."""
        if self.health <= 0:
            raise ValueError("health must be positive")
        if self.max_health <= 0:
            raise ValueError("max_health must be positive")
        if self.health > self.max_health:
            self.health = self.max_health
        if self.aggro_radius < 0:
            raise ValueError("aggro_radius cannot be negative")
        if self.attack_range < 0:
            raise ValueError("attack_range cannot be negative")
        if self.damage < 0:
            raise ValueError("damage cannot be negative")
        if self.speed < 0:
            raise ValueError("speed cannot be negative")

    def update(self, dt: float) -> None:
        """
        Update enemy position based on velocity.

        Args:
            dt: Delta time in seconds.
        """
        if dt < 0:
            raise ValueError("dt must be non-negative")
        if self.state == EnemyState.DEAD:
            return
        x, y = self.position
        vx, vy = self.velocity
        self.position = (x + vx * dt, y + vy * dt)

    def take_damage(self, amount: float) -> None:
        """
        Apply damage to enemy.

        Args:
            amount: Damage amount (non-negative).
        """
        if amount < 0:
            raise ValueError("damage amount cannot be negative")
        if self.state == EnemyState.DEAD:
            return
        self.health -= amount
        if self.health <= 0:
            self.health = 0
            self.state = EnemyState.DEAD

    def is_dead(self) -> bool:
        """Return True if enemy is dead."""
        return self.state == EnemyState.DEAD

    def distance_to(self, other_position: Tuple[float, float]) -> float:
        """
        Euclidean distance to another point.

        Args:
            other_position: (x, y) tuple.

        Returns:
            Distance.
        """
        x1, y1 = self.position
        x2, y2 = other_position
        return ((x1 - x2) ** 2 + (y1 - y2) ** 2) ** 0.5

    def in_aggro_range(self, player_position: Tuple[float, float]) -> bool:
        """Check if player is within aggro radius."""
        return self.distance_to(player_position) <= self.aggro_radius

    def in_attack_range(self, player_position: Tuple[float, float]) -> bool:
        """Check if player is within attack range."""
        return self.distance_to(player_position) <= self.attack_range

    def reset(self, position: Tuple[float, float], health: float) -> None:
        """
        Reset enemy for reuse from pool.

        Args:
            position: New position.
            health: New health (must be positive).
        """
        if health <= 0:
            raise ValueError("health must be positive")
        self.position = position
        self.velocity = (0.0, 0.0)
        self.health = health
        self.max_health = health
        self.state = EnemyState.PATROL
        # Keep other attributes as set by pool configuration.
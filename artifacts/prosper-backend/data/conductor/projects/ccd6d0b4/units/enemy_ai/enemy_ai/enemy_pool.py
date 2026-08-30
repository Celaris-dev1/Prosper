"""
Enemy pool for efficient reuse of enemy objects.
"""

from __future__ import annotations

from typing import Dict, List, Optional, Tuple

from .enemy import Enemy, EnemyState


class EnemyPool:
    """
    Manages a pool of Enemy instances to avoid frequent allocation.

    Attributes:
        _pool: Dictionary mapping enemy_id to Enemy.
        _next_id: Next available enemy ID.
        _active: Set of active enemy IDs.
    """

    def __init__(self, initial_size: int = 10) -> None:
        """
        Initialize pool with a number of pre-created enemies.

        Args:
            initial_size: Number of enemies to pre-create.
        """
        if initial_size < 0:
            raise ValueError("initial_size cannot be negative")
        self._pool: Dict[int, Enemy] = {}
        self._next_id = 0
        self._active: set[int] = set()
        for _ in range(initial_size):
            enemy = Enemy(enemy_id=self._next_id)
            self._pool[enemy.enemy_id] = enemy
            self._next_id += 1

    def spawn(
        self,
        position: Tuple[float, float],
        health: float = 100.0,
        aggro_radius: float = 200.0,
        attack_range: float = 50.0,
        damage: float = 10.0,
        speed: float = 50.0,
        enemy_type: str = "fighter",
    ) -> Enemy:
        """
        Spawn an enemy from the pool (or create new if none available).

        Args:
            position: Spawn position.
            health: Initial health.
            aggro_radius: Aggro radius.
            attack_range: Attack range.
            damage: Damage per attack.
            speed: Movement speed.
            enemy_type: Type of enemy.

        Returns:
            The spawned Enemy instance.
        """
        # Find an inactive enemy or create a new one.
        enemy = None
        for e in self._pool.values():
            if e.enemy_id not in self._active:
                enemy = e
                break
        if enemy is None:
            enemy = Enemy(enemy_id=self._next_id)
            self._pool[enemy.enemy_id] = enemy
            self._next_id += 1

        # Configure enemy.
        enemy.reset(position, health)
        enemy.aggro_radius = aggro_radius
        enemy.attack_range = attack_range
        enemy.damage = damage
        enemy.speed = speed
        enemy.type = enemy_type
        enemy.state = EnemyState.PATROL

        self._active.add(enemy.enemy_id)
        return enemy

    def despawn(self, enemy: Enemy) -> None:
        """
        Return an enemy to the pool (mark inactive).

        Args:
            enemy: Enemy to despawn.
        """
        if enemy.enemy_id not in self._active:
            raise ValueError("Enemy is not active")
        self._active.remove(enemy.enemy_id)
        enemy.state = EnemyState.DEAD  # Ensure it's not updated.

    def get_active_enemies(self) -> List[Enemy]:
        """Return list of active enemies."""
        return [self._pool[eid] for eid in self._active]

    def update_all(self, dt: float) -> None:
        """
        Update all active enemies.

        Args:
            dt: Delta time.
        """
        for enemy in self.get_active_enemies():
            enemy.update(dt)

    def clear(self) -> None:
        """Despawn all active enemies."""
        for eid in list(self._active):
            self.despawn(self._pool[eid])
"""
Enemy pooling system to reuse enemy objects and manage active enemies.
"""
from __future__ import annotations
from typing import List, Dict, Optional, Type
from .enemy import Enemy
from .pathfinding import Vector3, Grid
from player_controller import Player
from combat_system import CombatSystem


class EnemyPool:
    """
    Manages a pool of Enemy instances.
    Enemies are spawned, updated, and despawned (recycled).
    """
    def __init__(self, max_size: int = 100):
        if max_size <= 0:
            raise ValueError("max_size must be positive")
        self.max_size = int(max_size)
        self._pool: List[Enemy] = []          # inactive enemies
        self._active: List[Enemy] = []        # active enemies
        self._next_id = 0

    def spawn(self, enemy_type: str, position: Vector3, difficulty_level: int = 1,
              patrol_waypoints: Optional[List[Vector3]] = None) -> Enemy:
        """
        Get an enemy from the pool or create a new one if capacity allows.
        Returns the spawned enemy.
        """
        if len(self._active) >= self.max_size:
            raise RuntimeError("Enemy pool capacity reached")

        if self._pool:
            enemy = self._pool.pop()
            # Reinitialize
            enemy.__init__(enemy.id, enemy_type, position, difficulty_level, patrol_waypoints)
        else:
            enemy = Enemy(self._next_id, enemy_type, position, difficulty_level, patrol_waypoints)
            self._next_id += 1

        self._active.append(enemy)
        return enemy

    def despawn(self, enemy: Enemy) -> None:
        """Remove an enemy from active list and return it to the pool."""
        if enemy in self._active:
            self._active.remove(enemy)
            enemy.alive = False
            self._pool.append(enemy)

    def update_all(self, dt: float, player: Player, grid: Grid, combat: CombatSystem) -> None:
        """Update all active enemies."""
        for enemy in self._active:
            enemy.update(dt, player, grid, combat)
            if not enemy.alive:
                self.despawn(enemy)

    def get_active_enemies(self) -> List[Enemy]:
        """Return a copy of the active enemy list."""
        return list(self._active)

    def clear(self) -> None:
        """Despawn all active enemies."""
        for enemy in list(self._active):
            self.despawn(enemy)
"""EnemyManager coordinates spawning and updating of enemies."""
from typing import List, Optional, Tuple
from .enemy import Enemy
from .pool import EnemyPool


class EnemyManager:
    """High-level manager for all enemies in a level."""

    def __init__(self) -> None:
        self._pools: dict = {}
        self._active_enemies: List[Enemy] = []

    def register_pool(self, enemy_type: str, pool: EnemyPool) -> None:
        """Register a pool for a specific enemy type."""
        if not isinstance(enemy_type, str) or not enemy_type:
            raise ValueError("enemy_type must be a non-empty string")
        self._pools[enemy_type] = pool

    def spawn_enemy(self, enemy_type: str, x: float, y: float, health: float) -> Enemy:
        """Spawn an enemy from the registered pool."""
        if enemy_type not in self._pools:
            raise KeyError(f"No pool registered for enemy type '{enemy_type}'")
        enemy = self._pools[enemy_type].spawn(x, y, health)
        self._active_enemies.append(enemy)
        return enemy

    def despawn_enemy(self, enemy: Enemy) -> None:
        """Despawn an enemy and return it to its pool."""
        # Find which pool it belongs to (by scanning)
        for pool in self._pools.values():
            if enemy in pool._active:  # Accessing private for simplicity; could add method
                pool.despawn(enemy)
                break
        if enemy in self._active_enemies:
            self._active_enemies.remove(enemy)

    def update_all(self, dt: float, player_pos: Optional[Tuple[float, float]] = None) -> None:
        """Update all active enemies."""
        for enemy in self._active_enemies:
            enemy.update(dt, player_pos)

    def clear_all(self) -> None:
        """Despawn all enemies."""
        for enemy in list(self._active_enemies):
            self.despawn_enemy(enemy)
        self._active_enemies.clear()
"""
Enemy pooling system to avoid allocation overhead.
"""
from __future__ import annotations
from typing import List, Optional, Callable, Tuple
from .enemy import Enemy

class EnemyPool:
    """
    Manages a pool of Enemy instances for reuse.
    Supports spawning and despawning, with an optional factory for custom enemy types.
    """

    def __init__(self, factory: Optional[Callable[..., Enemy]] = None):
        self._pool: List[Enemy] = []
        self._active: List[Enemy] = []
        self._factory = factory or Enemy

    def spawn(self, *args, **kwargs) -> Enemy:
        """
        Get an enemy from the pool or create a new one if pool is empty.
        Enemy is added to active list.
        """
        if self._pool:
            enemy = self._pool.pop()
            # Reset enemy state for reuse
            enemy.state = EnemyState.PATROL
            enemy.health = enemy.max_health
            enemy.cooldown_timer = 0.0
            enemy.x = kwargs.get('x', 0.0)
            enemy.y = kwargs.get('y', 0.0)
            enemy.patrol_left = kwargs.get('patrol_left', enemy.patrol_left)
            enemy.patrol_right = kwargs.get('patrol_right', enemy.patrol_right)
            enemy.speed = kwargs.get('speed', enemy.speed)
            enemy.aggro_radius = kwargs.get('aggro_radius', enemy.aggro_radius)
            enemy.attack_range = kwargs.get('attack_range', enemy.attack_range)
            enemy.attack_cooldown = kwargs.get('attack_cooldown', enemy.attack_cooldown)
            enemy.damage = kwargs.get('damage', enemy.damage)
            enemy.max_health = kwargs.get('max_health', enemy.max_health)
            # Re-run post_init to set health and patrol center
            enemy.__post_init__()
        else:
            enemy = self._factory(*args, **kwargs)
        self._active.append(enemy)
        return enemy

    def despawn(self, enemy: Enemy) -> None:
        """Remove enemy from active list and return it to the pool."""
        if enemy in self._active:
            self._active.remove(enemy)
            enemy.state = EnemyState.DEAD
            self._pool.append(enemy)

    def update_all(self, dt: float, player_pos: Optional[Tuple[float, float]]) -> None:
        """Update all active enemies."""
        for enemy in self._active:
            enemy.update(dt, player_pos)

    def clear(self) -> None:
        """Despawn all active enemies."""
        for enemy in list(self._active):
            self.despawn(enemy)

    def __len__(self) -> int:
        return len(self._active)
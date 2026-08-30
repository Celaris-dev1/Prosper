"""Enemy pool for efficient reuse."""
from typing import List, Optional, Type, TypeVar
from .enemy import Enemy

T = TypeVar("T", bound=Enemy)


class EnemyPool:
    """Manages a pool of enemy instances."""

    def __init__(self, enemy_class: Type[T], initial_size: int = 10) -> None:
        if not isinstance(initial_size, int) or initial_size < 0:
            raise ValueError("initial_size must be a non-negative integer")
        self._enemy_class = enemy_class
        self._pool: List[T] = []
        self._active: List[T] = []
        for _ in range(initial_size):
            self._pool.append(self._create_enemy())

    def _create_enemy(self) -> T:
        """Create a new enemy instance."""
        return self._enemy_class()

    def spawn(self, x: float, y: float, health: float) -> T:
        """Get an enemy from pool or create new if empty."""
        if self._pool:
            enemy = self._pool.pop()
        else:
            enemy = self._create_enemy()
        enemy.respawn(x, y, health)
        self._active.append(enemy)
        return enemy

    def despawn(self, enemy: T) -> None:
        """Return enemy to pool."""
        if enemy in self._active:
            self._active.remove(enemy)
            self._pool.append(enemy)

    def update_all(self, dt: float, player_pos=None) -> None:
        """Update all active enemies."""
        for enemy in self._active:
            enemy.update(dt, player_pos)

    def active_count(self) -> int:
        return len(self._active)

    def clear(self) -> None:
        """Despawn all active enemies."""
        for enemy in list(self._active):
            self.despawn(enemy)
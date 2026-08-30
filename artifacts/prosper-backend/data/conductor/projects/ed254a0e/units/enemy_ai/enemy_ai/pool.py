"""Object pool for enemies to reduce allocation overhead."""
from typing import List, Optional, Callable, Any
from .enemy import Enemy


class EnemyPool:
    """Manages active and inactive Enemy instances."""

    def __init__(self, enemy_factory: Callable[..., Enemy], initial_size: int = 10) -> None:
        if initial_size < 0:
            raise ValueError("initial_size must be non-negative")
        self._factory = enemy_factory
        self._active: List[Enemy] = []
        self._inactive: List[Enemy] = []
        for i in range(initial_size):
            self._inactive.append(enemy_factory(i, 0, 0, 0, 0))

    @property
    def active_enemies(self) -> List[Enemy]:
        return self._active

    def acquire(self, x: float, y: float, speed: float, aggro_radius: float,
                attack_pattern: Optional[Callable[["Enemy", Any], None]] = None) -> Enemy:
        """Get an enemy from the pool, reinitializing it."""
        if self._inactive:
            enemy = self._inactive.pop()
            enemy.reset(x, y, speed, aggro_radius, attack_pattern)
        else:
            # Create new if pool exhausted
            enemy = self._factory(len(self._active) + len(self._inactive), x, y, speed, aggro_radius, attack_pattern)
        self._active.append(enemy)
        return enemy

    def release(self, enemy: Enemy) -> None:
        """Return an enemy to the pool."""
        if enemy in self._active:
            self._active.remove(enemy)
            enemy.kill()
            self._inactive.append(enemy)
        else:
            raise ValueError("Enemy not in active pool")

    def update_all(self, dt: float, player: Any) -> None:
        """Update all active enemies and remove dead ones."""
        for enemy in list(self._active):
            enemy.update(dt, player)
            if not enemy.alive:
                self.release(enemy)

    def clear(self) -> None:
        """Release all active enemies."""
        for enemy in list(self._active):
            self.release(enemy)
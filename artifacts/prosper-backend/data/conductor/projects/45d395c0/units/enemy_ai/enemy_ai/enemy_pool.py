"""
Object pool for enemies to reduce allocation overhead.
"""

from __future__ import annotations
from typing import List, Optional, Dict, Any, Callable, Tuple
import logging
from .enemy import Enemy

logger = logging.getLogger(__name__)

class EnemyPool:
    """
    Manages a pool of Enemy instances for reuse.
    Spawns new enemies on demand and recycles dead ones.
    """

    def __init__(
        self,
        factory: Callable[[str, Tuple[float, float], Dict[str, float]], Enemy],
        initial_size: int = 10,
        max_size: int = 100,
    ):
        """
        Args:
            factory: Callable that creates an Enemy instance.
            initial_size: Number of enemies to pre-allocate.
            max_size: Maximum number of enemies in pool.
        """
        self.factory = factory
        self.max_size = max_size
        self._available: List[Enemy] = []
        self._active: List[Enemy] = []

        for i in range(initial_size):
            enemy = factory(f"pool_{i}", (0, 0), {})
            enemy.is_active = False
            self._available.append(enemy)

    def spawn(
        self,
        position: Tuple[float, float],
        stats: Dict[str, float],
        enemy_id: Optional[str] = None,
    ) -> Optional[Enemy]:
        """
        Get an enemy from the pool or create a new one if possible.
        Returns None if pool is exhausted.
        """
        if self._available:
            enemy = self._available.pop()
            enemy.reset(position, stats)
            if enemy_id:
                enemy.id = enemy_id
        elif len(self._active) < self.max_size:
            # Create new enemy
            enemy = self.factory(f"dynamic_{len(self._active)}", position, stats)
        else:
            logger.warning("Enemy pool exhausted")
            return None

        self._active.append(enemy)
        return enemy

    def despawn(self, enemy: Enemy) -> None:
        """Return an enemy to the pool."""
        if enemy in self._active:
            self._active.remove(enemy)
            enemy.is_active = False
            self._available.append(enemy)

    def update(self, dt: float) -> None:
        """Update all active enemies."""
        # Iterate over a copy because enemies may die during update
        for enemy in list(self._active):
            enemy.update(dt)
            if not enemy.is_active:
                self.despawn(enemy)

    def clear(self) -> None:
        """Despawn all active enemies."""
        for enemy in list(self._active):
            self.despawn(enemy)

    @property
    def active_count(self) -> int:
        return len(self._active)

    @property
    def available_count(self) -> int:
        return len(self._available)
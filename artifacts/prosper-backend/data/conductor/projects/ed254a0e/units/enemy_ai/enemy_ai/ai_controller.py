"""Main AI controller: spawns enemies based on level, updates pool."""
from typing import Any, Optional, Callable
from .pool import EnemyPool
from .enemy import Enemy
from .boss import BossEnemy


class AIController:
    """Coordinates enemy spawning and updates.

    Assumes level_system.Level provides:
        - difficulty (float)
        - spawn_interval (float)
        - boss_spawn_threshold (float)
    """

    def __init__(self, pool: EnemyPool, level: Any, player: Any) -> None:
        self.pool = pool
        self.level = level
        self.player = player
        self._spawn_timer = 0.0
        self._boss_spawned = False

    def update(self, dt: float) -> None:
        """Update all enemies and handle spawning."""
        if dt < 0:
            raise ValueError("dt must be non-negative")
        self._spawn_timer += dt
        if self._spawn_timer >= self.level.spawn_interval:
            self._spawn_timer = 0.0
            self._spawn_enemy()

        # Boss spawn logic (once per level)
        if not self._boss_spawned and self.level.difficulty >= self.level.boss_spawn_threshold:
            self._spawn_boss()
            self._boss_spawned = True

        self.pool.update_all(dt, self.player)

    def _spawn_enemy(self) -> None:
        """Spawn a regular enemy from the right side."""
        import random
        x = 800.0  # screen width assumption
        y = random.uniform(0, 600)
        speed = 50.0 + self.level.difficulty * 10
        aggro_radius = 150.0
        self.pool.acquire(x, y, speed, aggro_radius)

    def _spawn_boss(self) -> None:
        """Spawn a boss enemy with phases."""
        phases = [
            {'speed_multiplier': 1.0, 'aggro_radius_multiplier': 1.0},
            {'speed_multiplier': 1.5, 'aggro_radius_multiplier': 1.2},
            {'speed_multiplier': 2.0, 'aggro_radius_multiplier': 1.5},
        ]
        boss = BossEnemy(
            enemy_id=999,
            x=800.0,
            y=300.0,
            speed=30.0,
            aggro_radius=200.0,
            phases=phases
        )
        # Add directly to pool's active list (bypass acquire for custom init)
        self.pool._active.append(boss)  # internal access for simplicity
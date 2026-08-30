from __future__ import annotations
from dataclasses import dataclass, field
from typing import List, Optional
from .enemy import Enemy, EnemyType


@dataclass
class WaveManager:
    wave_number: int = 0
    enemies_spawned: List[Enemy] = field(default_factory=list)
    spawn_timer: float = 0.0
    spawn_interval: float = 1.0
    enemies_to_spawn: List[Enemy] = field(default_factory=list)
    _next_enemy_id: int = 0

    def start_wave(self) -> None:
        """Begin the next wave, generating enemy list."""
        self.wave_number += 1
        self.enemies_to_spawn = self._generate_wave(self.wave_number)
        self.enemies_spawned.clear()
        self.spawn_timer = 0.0

    def _generate_wave(self, wave: int) -> List[Enemy]:
        """Generate a list of enemies for the given wave number."""
        enemies = []
        # Simple scaling: more enemies and tougher types as wave increases
        base_count = 5 + wave * 2
        for i in range(base_count):
            if wave % 10 == 0:
                etype = EnemyType.BOSS
                health = 500 + wave * 50
                speed = 1.0
                reward = 500
            elif wave % 5 == 0:
                etype = EnemyType.WYVERN
                health = 100 + wave * 10
                speed = 2.0
                reward = 100
            else:
                etype = EnemyType.RAIDER
                health = 50 + wave * 5
                speed = 3.0
                reward = 20
            enemies.append(Enemy(
                id=self._next_enemy_id,
                enemy_type=etype,
                health=health,
                max_health=health,
                speed=speed,
                reward=reward,
                position=(0.0, 0.0),
                path=[(0.0, 0.0), (10.0, 0.0), (10.0, 10.0), (0.0, 10.0)],
            ))
            self._next_enemy_id += 1
        return enemies

    def update(self, dt: float) -> None:
        """Spawn enemies over time."""
        if not self.enemies_to_spawn:
            return
        self.spawn_timer += dt
        while self.spawn_timer >= self.spawn_interval and self.enemies_to_spawn:
            enemy = self.enemies_to_spawn.pop(0)
            self.enemies_spawned.append(enemy)
            self.spawn_timer -= self.spawn_interval

    def is_wave_complete(self) -> bool:
        """True if all enemies have spawned and all are dead or reached end."""
        if self.enemies_to_spawn:
            return False
        return all(not e.is_alive() or e.reached_end() for e in self.enemies_spawned)

    def get_active_enemies(self) -> List[Enemy]:
        """Return enemies that are alive and not at the end."""
        return [e for e in self.enemies_spawned if e.is_alive() and not e.reached_end()]
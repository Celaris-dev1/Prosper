from enum import Enum
from typing import Tuple, List

class EnemyType(Enum):
    RAIDER = "raider"
    WYVERN = "wyvern"
    BOSS = "boss"

class Enemy:
    def __init__(self, enemy_type: EnemyType, path: List[Tuple[int, int]], speed: float = 1.0):
        self.enemy_type = enemy_type
        self.path = path
        self.path_index = 0
        self.position = path[0] if path else (0, 0)
        self.health = self._get_base_health()
        self.max_health = self.health
        self.speed = speed
        self.reward = self._get_reward()
        self.alive = True

    def _get_base_health(self) -> float:
        return {
            EnemyType.RAIDER: 50,
            EnemyType.WYVERN: 100,
            EnemyType.BOSS: 500,
        }[self.enemy_type]

    def _get_reward(self) -> int:
        return {
            EnemyType.RAIDER: 10,
            EnemyType.WYVERN: 25,
            EnemyType.BOSS: 100,
        }[self.enemy_type]

    def move(self, dt: float) -> None:
        if not self.alive or self.path_index >= len(self.path):
            return
        # Simple movement: move towards next waypoint
        target = self.path[self.path_index]
        dx = target[0] - self.position[0]
        dy = target[1] - self.position[1]
        distance = (dx**2 + dy**2) ** 0.5
        if distance < 0.1:
            self.path_index += 1
            if self.path_index < len(self.path):
                self.position = self.path[self.path_index]
        else:
            step = self.speed * dt
            if step >= distance:
                self.position = target
                self.path_index += 1
            else:
                self.position = (
                    self.position[0] + dx / distance * step,
                    self.position[1] + dy / distance * step,
                )

    def take_damage(self, damage: float) -> None:
        self.health -= damage
        if self.health <= 0:
            self.alive = False

    def is_alive(self) -> bool:
        return self.alive

    def reached_end(self) -> bool:
        return self.path_index >= len(self.path)
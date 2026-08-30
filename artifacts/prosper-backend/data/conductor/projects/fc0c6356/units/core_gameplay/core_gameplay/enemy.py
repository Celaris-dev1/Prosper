from __future__ import annotations
from dataclasses import dataclass
from enum import Enum
from typing import List, Tuple


class EnemyType(Enum):
    RAIDER = "raider"
    WYVERN = "wyvern"
    BOSS = "boss"


@dataclass
class Enemy:
    id: int
    enemy_type: EnemyType
    health: float
    max_health: float
    speed: float
    reward: int
    position: Tuple[float, float]
    path: List[Tuple[float, float]]
    path_index: int = 0
    alive: bool = True

    def __post_init__(self) -> None:
        if self.max_health <= 0:
            raise ValueError("max_health must be positive")
        if self.speed <= 0:
            raise ValueError("speed must be positive")
        if self.reward < 0:
            raise ValueError("reward cannot be negative")
        if not self.path:
            raise ValueError("path cannot be empty")
        self.position = self.path[0]

    def move(self, dt: float) -> None:
        """Move along the path based on speed and dt."""
        if not self.alive or self.path_index >= len(self.path) - 1:
            return

        target = self.path[self.path_index + 1]
        dx = target[0] - self.position[0]
        dy = target[1] - self.position[1]
        distance = (dx ** 2 + dy ** 2) ** 0.5
        if distance == 0:
            self.path_index += 1
            return

        step = self.speed * dt
        if step >= distance:
            self.position = target
            self.path_index += 1
        else:
            ratio = step / distance
            self.position = (
                self.position[0] + dx * ratio,
                self.position[1] + dy * ratio,
            )

    def take_damage(self, amount: float) -> None:
        """Reduce health by amount, mark dead if health <= 0."""
        if not self.alive:
            return
        self.health -= amount
        if self.health <= 0:
            self.health = 0
            self.alive = False

    def is_alive(self) -> bool:
        return self.alive

    def reached_end(self) -> bool:
        return self.path_index >= len(self.path) - 1
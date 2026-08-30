from enum import Enum
from typing import Tuple, Optional

class TowerType(Enum):
    BASIC = "basic"
    SNIPER = "sniper"
    CANNON = "cannon"
    FROST = "frost"

class Tower:
    def __init__(self, tower_type: TowerType, position: Tuple[int, int], level: int = 1):
        self.tower_type = tower_type
        self.position = position
        self.level = level
        self.stats = self._get_stats()
        self.cooldown = 0.0

    def _get_stats(self) -> dict:
        # Base stats per type, scaled by level
        base = {
            TowerType.BASIC: {"damage": 10, "range": 3.0, "fire_rate": 1.0, "cost": 50},
            TowerType.SNIPER: {"damage": 40, "range": 6.0, "fire_rate": 0.5, "cost": 100},
            TowerType.CANNON: {"damage": 25, "range": 4.0, "fire_rate": 0.7, "cost": 75},
            TowerType.FROST: {"damage": 5, "range": 3.5, "fire_rate": 1.2, "cost": 60},
        }[self.tower_type]
        # Scale damage and range with level
        return {
            "damage": base["damage"] * (1 + 0.5 * (self.level - 1)),
            "range": base["range"] * (1 + 0.1 * (self.level - 1)),
            "fire_rate": base["fire_rate"],
            "cost": base["cost"],
        }

    def upgrade(self) -> bool:
        if self.level >= 3:
            return False
        self.level += 1
        self.stats = self._get_stats()
        return True

    def can_shoot(self, dt: float) -> bool:
        self.cooldown -= dt
        if self.cooldown <= 0:
            self.cooldown = 1.0 / self.stats["fire_rate"]
            return True
        return False

    def shoot(self, enemy: "Enemy") -> float:
        # Returns damage dealt
        return self.stats["damage"]
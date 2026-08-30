from __future__ import annotations
from dataclasses import dataclass, field
from enum import Enum
from typing import Optional


class TowerType(Enum):
    BASIC = "basic"
    SNIPER = "sniper"
    CANNON = "cannon"
    FROST = "frost"


@dataclass
class Tower:
    id: int
    tower_type: TowerType
    position: tuple[float, float]
    level: int = 1
    damage: float = 10.0
    range: float = 5.0
    fire_rate: float = 1.0  # shots per second
    cost: int = 100
    upgrade_cost: int = 50
    sell_value: int = 75

    # Base stats per type (overridden in __post_init__)
    _BASE_STATS: dict[TowerType, dict] = field(default_factory=lambda: {
        TowerType.BASIC: {"damage": 10, "range": 5, "fire_rate": 1.0, "cost": 100, "upgrade_cost": 50, "sell_value": 75},
        TowerType.SNIPER: {"damage": 40, "range": 10, "fire_rate": 0.5, "cost": 200, "upgrade_cost": 100, "sell_value": 150},
        TowerType.CANNON: {"damage": 25, "range": 6, "fire_rate": 0.8, "cost": 150, "upgrade_cost": 75, "sell_value": 110},
        TowerType.FROST: {"damage": 5, "range": 4, "fire_rate": 1.5, "cost": 120, "upgrade_cost": 60, "sell_value": 90},
    }, init=False, repr=False)

    def __post_init__(self) -> None:
        stats = self._BASE_STATS[self.tower_type]
        self.damage = stats["damage"]
        self.range = stats["range"]
        self.fire_rate = stats["fire_rate"]
        self.cost = stats["cost"]
        self.upgrade_cost = stats["upgrade_cost"]
        self.sell_value = stats["sell_value"]

    def upgrade(self) -> bool:
        """Upgrade the tower, increasing damage and range. Returns True if successful."""
        if self.level >= 5:
            return False
        self.level += 1
        self.damage *= 1.2
        self.range *= 1.1
        self.fire_rate *= 1.05
        self.upgrade_cost = int(self.upgrade_cost * 1.5)
        self.sell_value = int(self.sell_value * 1.2)
        return True

    def get_damage(self) -> float:
        return self.damage

    def get_range(self) -> float:
        return self.range

    def get_fire_rate(self) -> float:
        return self.fire_rate

    def get_cost(self) -> int:
        return self.cost

    def get_sell_value(self) -> int:
        return self.sell_value

    def can_afford_upgrade(self, currency: int) -> bool:
        return currency >= self.upgrade_cost
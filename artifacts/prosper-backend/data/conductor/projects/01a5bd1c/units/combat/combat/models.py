from dataclasses import dataclass
from typing import Optional

@dataclass
class Combatant:
    id: str
    name: str
    max_health: int
    health: int
    attack: int
    defense: int
    level: int = 1
    alive: bool = True

    def take_damage(self, damage: int) -> int:
        self.health = max(0, self.health - damage)
        if self.health == 0:
            self.alive = False
        return self.health

    def heal(self, amount: int) -> int:
        self.health = min(self.max_health, self.health + amount)
        return self.health

@dataclass
class AttackResult:
    attacker_id: str
    defender_id: str
    damage_dealt: int
    defender_health_remaining: int
    defender_alive: bool
    critical_hit: bool = False
    message: str = ""
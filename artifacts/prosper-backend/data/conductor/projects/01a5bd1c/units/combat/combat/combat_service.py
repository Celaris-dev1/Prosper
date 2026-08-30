import random
import uuid
from typing import Dict, Optional
from .models import Combatant, AttackResult

class CombatService:
    def __init__(self):
        self.combatants: Dict[str, Combatant] = {}

    def register_combatant(self, name: str, max_health: int, attack: int, defense: int, level: int = 1) -> Combatant:
        cid = str(uuid.uuid4())
        combatant = Combatant(
            id=cid,
            name=name,
            max_health=max_health,
            health=max_health,
            attack=attack,
            defense=defense,
            level=level
        )
        self.combatants[cid] = combatant
        return combatant

    def get_combatant(self, combatant_id: str) -> Optional[Combatant]:
        return self.combatants.get(combatant_id)

    def calculate_damage(self, attacker: Combatant, defender: Combatant) -> tuple[int, bool]:
        base = max(1, attacker.attack - defender.defense // 2)
        variation = random.uniform(0.8, 1.2)
        damage = int(base * variation)
        critical = random.random() < 0.1
        if critical:
            damage *= 2
        return max(1, damage), critical

    def attack(self, attacker_id: str, defender_id: str) -> AttackResult:
        attacker = self.get_combatant(attacker_id)
        defender = self.get_combatant(defender_id)
        if not attacker or not defender:
            raise ValueError("Combatant not found")
        if not attacker.alive:
            raise ValueError("Attacker is dead")
        if not defender.alive:
            raise ValueError("Defender is already dead")

        damage, critical = self.calculate_damage(attacker, defender)
        remaining_health = defender.take_damage(damage)
        result = AttackResult(
            attacker_id=attacker_id,
            defender_id=defender_id,
            damage_dealt=damage,
            defender_health_remaining=remaining_health,
            defender_alive=defender.alive,
            critical_hit=critical,
            message=f"{attacker.name} attacks {defender.name} for {damage} damage."
        )
        return result

    def heal(self, combatant_id: str, amount: int) -> int:
        combatant = self.get_combatant(combatant_id)
        if not combatant:
            raise ValueError("Combatant not found")
        return combatant.heal(amount)
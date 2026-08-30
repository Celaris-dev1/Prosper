from models import PlayerState

def calculate_damage(attacker: PlayerState, defender: PlayerState, weapon_power: int) -> int:
    base_damage = attacker.attack_power + weapon_power
    damage = max(0, base_damage - defender.defense)
    return damage

def apply_damage(defender: PlayerState, damage: int) -> PlayerState:
    new_health = max(0, defender.health - damage)
    return defender.copy(update={"health": new_health})

def heal_player(player: PlayerState, heal_amount: int) -> PlayerState:
    new_health = min(player.max_health, player.health + heal_amount)
    return player.copy(update={"health": new_health})

def is_alive(player: PlayerState) -> bool:
    return player.health > 0
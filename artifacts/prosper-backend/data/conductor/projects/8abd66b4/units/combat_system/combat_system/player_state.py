"""
Player health and shield management.
"""

class PlayerState:
    def __init__(self, player_id: str, max_health: float = 100.0, max_shield: float = 50.0):
        self.player_id = player_id
        self.max_health = max_health
        self.max_shield = max_shield
        self.health = max_health
        self.shield = max_shield

    def take_damage(self, damage: float) -> float:
        """Apply damage, shield first, then health. Returns overkill amount (negative if dead)."""
        if damage <= 0:
            return 0.0
        # Shield absorbs first
        shield_absorbed = min(self.shield, damage)
        self.shield -= shield_absorbed
        remaining = damage - shield_absorbed
        if remaining > 0:
            self.health -= remaining
            if self.health < 0:
                overkill = -self.health
                self.health = 0
                return overkill
        return 0.0

    def is_alive(self) -> bool:
        return self.health > 0

    def heal(self, amount: float) -> None:
        if amount <= 0:
            return
        self.health = min(self.max_health, self.health + amount)

    def recharge_shield(self, amount: float) -> None:
        if amount <= 0:
            return
        self.shield = min(self.max_shield, self.shield + amount)

    def to_dict(self) -> dict:
        return {
            "player_id": self.player_id,
            "health": self.health,
            "shield": self.shield,
        }
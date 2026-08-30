"""Attack patterns with cooldown and damage."""
from typing import Optional, Tuple


class AttackPattern:
    """Defines an attack with cooldown and damage."""

    def __init__(self, damage: float = 10.0, cooldown: float = 1.0, range: float = 50.0) -> None:
        self._damage = self._validate_damage(damage)
        self._cooldown = self._validate_cooldown(cooldown)
        self._range = self._validate_range(range)
        self._last_attack_time = 0.0

    @staticmethod
    def _validate_damage(value: float) -> float:
        if not isinstance(value, (int, float)):
            raise TypeError("Damage must be numeric")
        if value < 0:
            raise ValueError("Damage cannot be negative")
        return float(value)

    @staticmethod
    def _validate_cooldown(value: float) -> float:
        if not isinstance(value, (int, float)):
            raise TypeError("Cooldown must be numeric")
        if value < 0:
            raise ValueError("Cooldown cannot be negative")
        return float(value)

    @staticmethod
    def _validate_range(value: float) -> float:
        if not isinstance(value, (int, float)):
            raise TypeError("Range must be numeric")
        if value < 0:
            raise ValueError("Range cannot be negative")
        return float(value)

    def can_attack(self, current_time: float) -> bool:
        """Check if attack is off cooldown."""
        return (current_time - self._last_attack_time) >= self._cooldown

    def attack(self, enemy, player_pos: Optional[Tuple[float, float]], current_time: float) -> bool:
        """Attempt attack; returns True if attack executed."""
        if player_pos is None:
            return False
        if not self.can_attack(current_time):
            return False
        # Check range
        dx = enemy.x - player_pos[0]
        dy = enemy.y - player_pos[1]
        dist_sq = dx * dx + dy * dy
        if dist_sq > (self._range * self._range):
            return False
        self._last_attack_time = current_time
        # In a real game, this would apply damage to player.
        # Here we just return True to indicate attack occurred.
        return True

    def update(self, enemy, dt: float, player_pos: Optional[Tuple[float, float]]) -> None:
        """Update attack logic; called each frame."""
        # We need a time source; we'll use a simple internal accumulator.
        # For simplicity, we'll use dt as time increment.
        # In a real system, we'd pass absolute time.
        # We'll store an internal clock.
        if not hasattr(self, "_clock"):
            self._clock = 0.0
        self._clock += dt
        if player_pos is not None:
            self.attack(enemy, player_pos, self._clock)
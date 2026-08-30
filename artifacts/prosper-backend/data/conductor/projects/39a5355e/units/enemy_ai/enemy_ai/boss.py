"""
Boss enemy with multiple phases. Extends Enemy with phase-based behavior.
"""
from __future__ import annotations
from typing import Optional, Tuple, List
from .enemy import Enemy, EnemyState
import math

class Boss(Enemy):
    """
    Boss enemy with phase transitions based on health percentage.
    Each phase can have different speed, attack patterns, and aggro radius.
    """

    def __init__(
        self,
        x: float,
        y: float,
        patrol_left: float,
        patrol_right: float,
        phase_thresholds: List[float] = None,
        **kwargs
    ):
        # phase_thresholds: list of health fractions (0-1) that trigger phase change, sorted descending
        super().__init__(x, y, patrol_left, patrol_right, **kwargs)
        self.phase_thresholds = phase_thresholds or [0.7, 0.4, 0.2]  # default phases
        self.phase = 0
        self._original_speed = self.speed
        self._original_aggro = self.aggro_radius
        self._original_attack_range = self.attack_range
        self._original_damage = self.damage

    def take_damage(self, amount: int) -> None:
        """Override to trigger phase changes."""
        old_health = self.health
        super().take_damage(amount)
        if self.state != EnemyState.DEAD:
            # Check phase transition
            health_ratio = self.health / self.max_health
            # Find the highest threshold that we've dropped below
            new_phase = self.phase
            for i, thr in enumerate(self.phase_thresholds):
                if health_ratio <= thr:
                    new_phase = i + 1  # phase index starts at 0
            if new_phase > self.phase:
                self.phase = new_phase
                self._apply_phase(self.phase)

    def _apply_phase(self, phase: int) -> None:
        """Adjust stats based on phase number."""
        # Example scaling: speed increases, aggro increases, damage increases
        self.speed = self._original_speed * (1 + 0.2 * phase)
        self.aggro_radius = self._original_aggro * (1 + 0.1 * phase)
        self.attack_range = self._original_attack_range * (1 + 0.1 * phase)
        self.damage = self._original_damage * (1 + 0.3 * phase)
        # Could also change patrol bounds or enable new attack patterns

    def _attack(self, player_pos: Optional[Tuple[float, float]]) -> None:
        """
        Boss attacks: could be area attacks, projectiles, etc.
        For now, extend base attack with phase-specific behavior.
        """
        # Example: in phase 2 and above, attack deals double damage
        if self.phase >= 2:
            # Modify damage temporarily
            original_damage = self.damage
            self.damage = original_damage * 2
            super()._attack(player_pos)
            self.damage = original_damage
        else:
            super()._attack(player_pos)
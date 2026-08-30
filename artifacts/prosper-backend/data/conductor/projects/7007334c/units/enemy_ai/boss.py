from __future__ import annotations
from typing import Tuple, Optional
import math
import random
import logging
from .enemy import BaseEnemy

logger = logging.getLogger(__name__)

class BossEnemy(BaseEnemy):
    """
    Boss variant with multiple phases based on health thresholds.
    Phases alter speed, attack patterns, and aggro radius.
    """

    def __init__(
        self,
        x: float,
        y: float,
        patrol_range: Tuple[float, float] = (0, 20),
        speed: float = 0.8,
        aggro_radius: float = 10.0,
        attack_range: float = 2.0,
        attack_cooldown: float = 2.0,
        max_health: float = 500.0,
        phases: Optional[dict] = None,
    ) -> None:
        """
        Initialize boss.

        Args:
            phases: Optional dict mapping phase index (1-based) to modifiers:
                    {"speed_multiplier": float, "aggro_multiplier": float,
                     "attack_cooldown": float, "pattern": str}
                    If None, default three phases are generated.
        """
        super().__init__(x, y, patrol_range, speed, aggro_radius, attack_range, attack_cooldown, max_health)
        self._max_health = max_health
        self._phase = 1
        self._phase_thresholds = [0.66, 0.33]  # health fractions for phase changes
        self._base_speed = speed
        self._base_aggro = aggro_radius
        self._base_attack_cooldown = attack_cooldown
        self._phase_config = phases if phases else self._default_phases()

    def _default_phases(self) -> dict:
        return {
            1: {"speed_multiplier": 1.0, "aggro_multiplier": 1.0, "attack_cooldown": self._base_attack_cooldown, "pattern": "single"},
            2: {"speed_multiplier": 1.3, "aggro_multiplier": 1.5, "attack_cooldown": self._base_attack_cooldown * 0.8, "pattern": "burst"},
            3: {"speed_multiplier": 1.6, "aggro_multiplier": 2.0, "attack_cooldown": self._base_attack_cooldown * 0.6, "pattern": "spread"}
        }

    @property
    def phase(self) -> int:
        return self._phase

    def take_damage(self, amount: float) -> None:
        """Override to check phase transitions."""
        super().take_damage(amount)
        if not self.is_alive:
            return
        health_ratio = self.health / self._max_health
        new_phase = self._phase
        for threshold in self._phase_thresholds:
            if health_ratio <= threshold and self._phase < len(self._phase_config):
                new_phase = self._phase + 1
                break
        if new_phase != self._phase:
            self._set_phase(new_phase)

    def _set_phase(self, phase: int) -> None:
        """Apply phase modifiers."""
        cfg = self._phase_config[phase]
        self._phase = phase
        self.speed = self._base_speed * cfg["speed_multiplier"]
        self.aggro_radius = self._base_aggro * cfg["aggro_multiplier"]
        self.attack_cooldown = cfg["attack_cooldown"]
        logger.info(f"Boss entered phase {phase}")

    def _attack(self, player_pos: Optional[Tuple[float, float]]) -> None:
        """Attack pattern varies by phase."""
        if player_pos is None:
            return
        pattern = self._phase_config[self._phase]["pattern"]
        if pattern == "single":
            self._single_attack(player_pos)
        elif pattern == "burst":
            self._burst_attack(player_pos)
        elif pattern == "spread":
            self._spread_attack(player_pos)
        # Reset cooldown
        self._attack_timer = self.attack_cooldown
        self.state = self.CHASE

    def _single_attack(self, player_pos: Tuple[float, float]) -> None:
        logger.info(f"Boss single attack toward {player_pos}")

    def _burst_attack(self, player_pos: Tuple[float, float]) -> None:
        logger.info(f"Boss burst attack: 3 quick hits toward {player_pos}")

    def _spread_attack(self, player_pos: Tuple[float, float]) -> None:
        logger.info(f"Boss spread attack: projectiles in 5 directions from {player_pos}")

    def reset(self, x: float, y: float) -> None:
        super().reset(x, y)
        self._phase = 1
        self.speed = self._base_speed
        self.aggro_radius = self._base_aggro
        self.attack_cooldown = self._base_attack_cooldown

# Example usage
if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    boss = BossEnemy(x=0, y=0, max_health=100)
    dt = 0.016
    for i in range(200):
        boss.update(dt, player_pos=(5, 0))
        if i % 50 == 0:
            boss.take_damage(20)
        print(f"Phase: {boss.phase}, Health: {boss.health:.1f}")
    print(boss)
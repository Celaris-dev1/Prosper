"""Boss enemy with multiple phases."""
from typing import List, Optional, Tuple
from .enemy import Enemy
from .attack import AttackPattern
from .patrol import PatrolBehavior
from .aggro import AggroBehavior


class BossEnemy(Enemy):
    """Boss with phase-based behavior changes."""

    def __init__(
        self,
        x: float = 0.0,
        y: float = 0.0,
        health: float = 500.0,
        speed: float = 0.5,
    ) -> None:
        super().__init__(x, y, health, speed)
        self._phases: List[dict] = []
        self._current_phase = 0
        self._phase_health_thresholds: List[float] = []

    def add_phase(
        self,
        health_threshold: float,
        patrol: Optional[PatrolBehavior] = None,
        aggro: Optional[AggroBehavior] = None,
        attack: Optional[AttackPattern] = None,
    ) -> None:
        """Add a phase with a health threshold (absolute health value)."""
        if not isinstance(health_threshold, (int, float)):
            raise TypeError("health_threshold must be numeric")
        if health_threshold < 0:
            raise ValueError("health_threshold cannot be negative")
        self._phases.append({
            "threshold": float(health_threshold),
            "patrol": patrol,
            "aggro": aggro,
            "attack": attack,
        })
        self._phase_health_thresholds.append(float(health_threshold))

    def update(self, dt: float, player_pos: Optional[Tuple[float, float]] = None) -> None:
        """Update boss, checking phase transitions."""
        super().update(dt, player_pos)
        if not self._alive:
            return
        # Check phase transitions based on current health
        for i, phase in enumerate(self._phases):
            if self.health <= phase["threshold"]:
                if i != self._current_phase:
                    self._current_phase = i
                    self._apply_phase(phase)
                break

    def _apply_phase(self, phase: dict) -> None:
        """Apply behaviors from a phase."""
        self.set_patrol(phase.get("patrol"))
        self.set_aggro(phase.get("aggro"))
        self.set_attack(phase.get("attack"))
        # Optionally change speed or other attributes
        if "speed" in phase:
            self.speed = phase["speed"]

    @property
    def current_phase(self) -> int:
        return self._current_phase
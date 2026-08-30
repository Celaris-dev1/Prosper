"""Boss enemy with multiple phases."""
from typing import List, Callable, Any, Optional
from .enemy import Enemy, EnemyState


class BossEnemy(Enemy):
    """A boss that cycles through phases, each altering behavior.

    Phases are defined as a list of dicts with keys:
        - 'speed_multiplier' (float)
        - 'aggro_radius_multiplier' (float)
        - 'attack_pattern' (callable, optional)
    """

    def __init__(
        self,
        enemy_id: int,
        x: float,
        y: float,
        speed: float,
        aggro_radius: float,
        phases: List[dict],
        attack_pattern: Optional[Callable[["Enemy", Any], None]] = None,
    ) -> None:
        super().__init__(enemy_id, x, y, speed, aggro_radius, attack_pattern)
        if not phases:
            raise ValueError("phases must not be empty")
        self.phases = phases
        self._phase_index = 0
        self._apply_phase()

    def _apply_phase(self) -> None:
        phase = self.phases[self._phase_index]
        self.speed = self.speed * phase.get('speed_multiplier', 1.0)
        self.aggro_radius = self.aggro_radius * phase.get('aggro_radius_multiplier', 1.0)
        self.attack_pattern = phase.get('attack_pattern', self.attack_pattern)

    @property
    def phase(self) -> int:
        return self._phase_index

    def next_phase(self) -> None:
        """Advance to next phase; if last, kill boss."""
        if self._phase_index < len(self.phases) - 1:
            self._phase_index += 1
            self._apply_phase()
        else:
            self.kill()

    def update(self, dt: float, player: Any) -> None:
        """Override to check phase transitions based on health (simulated)."""
        # Simulate health threshold: if x < some value, advance phase
        # For demo, we advance when x < 100 (arbitrary)
        if self.x < 100 and self._phase_index < len(self.phases) - 1:
            self.next_phase()
        super().update(dt, player)

    def reset(self, x: float, y: float, speed: float, aggro_radius: float,
              attack_pattern: Optional[Callable[["Enemy", Any], None]] = None) -> None:
        """Reset boss to initial phase."""
        super().reset(x, y, speed, aggro_radius, attack_pattern)
        self._phase_index = 0
        self._apply_phase()
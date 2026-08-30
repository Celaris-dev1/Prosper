"""Base enemy AI with state machine: patrol, aggro, attack."""
from enum import Enum, auto
from typing import Optional, Callable, Any


class EnemyState(Enum):
    PATROL = auto()
    AGGRO = auto()
    ATTACK = auto()
    DEAD = auto()


class Enemy:
    """A pooled enemy with simple AI states.

    Assumes player_controller.Player has attributes: x, y (floats).
    Movement is leftward (negative x) for patrol; aggro steers toward player.
    """

    def __init__(
        self,
        enemy_id: int,
        x: float,
        y: float,
        speed: float,
        aggro_radius: float,
        attack_pattern: Optional[Callable[["Enemy", Any], None]] = None,
    ) -> None:
        self.id = enemy_id
        self.x = x
        self.y = y
        self.speed = speed
        self.aggro_radius = aggro_radius
        self.attack_pattern = attack_pattern
        self.state = EnemyState.PATROL
        self.alive = True
        self._validate()

    def _validate(self) -> None:
        if self.speed < 0:
            raise ValueError("speed must be non-negative")
        if self.aggro_radius < 0:
            raise ValueError("aggro_radius must be non-negative")

    def reset(self, x: float, y: float, speed: float, aggro_radius: float,
              attack_pattern: Optional[Callable[["Enemy", Any], None]] = None) -> None:
        """Reinitialize for pooling."""
        self.x = x
        self.y = y
        self.speed = speed
        self.aggro_radius = aggro_radius
        self.attack_pattern = attack_pattern
        self.state = EnemyState.PATROL
        self.alive = True
        self._validate()

    def set_state(self, new_state: EnemyState) -> None:
        if not isinstance(new_state, EnemyState):
            raise TypeError("new_state must be an EnemyState")
        self.state = new_state

    def update(self, dt: float, player: Any) -> None:
        """Advance AI based on current state."""
        if not self.alive:
            return
        if dt < 0:
            raise ValueError("dt must be non-negative")

        # Distance to player (simple Euclidean)
        dx = player.x - self.x
        dy = player.y - self.y
        dist_sq = dx * dx + dy * dy

        if self.state == EnemyState.PATROL:
            # Move left
            self.x -= self.speed * dt
            # Check aggro
            if dist_sq <= self.aggro_radius ** 2:
                self.set_state(EnemyState.AGGRO)
        elif self.state == EnemyState.AGGRO:
            # Move toward player (adjust y, keep x moving left)
            self.x -= self.speed * dt
            if dist_sq > 0:
                self.y += (dy / (dist_sq ** 0.5)) * self.speed * dt * 0.5
            # If close enough, switch to attack
            if dist_sq <= (self.aggro_radius * 0.3) ** 2:
                self.set_state(EnemyState.ATTACK)
        elif self.state == EnemyState.ATTACK:
            # Attack pattern (default: speed boost)
            if self.attack_pattern:
                self.attack_pattern(self, player)
            else:
                self.x -= self.speed * 2 * dt
            # After attack, go back to aggro (or could die)
            self.set_state(EnemyState.AGGRO)
        elif self.state == EnemyState.DEAD:
            self.alive = False

    def kill(self) -> None:
        self.alive = False
        self.state = EnemyState.DEAD

    def __repr__(self) -> str:
        return f"Enemy(id={self.id}, state={self.state.name}, x={self.x:.2f}, y={self.y:.2f})"
"""Base Enemy class with health, position, and behavior components."""
from typing import Optional, Tuple


class Enemy:
    """Represents a basic enemy with position, health, and behavior hooks."""

    def __init__(
        self,
        x: float = 0.0,
        y: float = 0.0,
        health: float = 100.0,
        speed: float = 1.0,
    ) -> None:
        self._x = self._validate_coord(x)
        self._y = self._validate_coord(y)
        self._health = self._validate_health(health)
        self._speed = self._validate_speed(speed)
        self._alive = True
        self._state = "idle"  # idle, patrol, aggro, attack, dead
        self._patrol = None
        self._aggro = None
        self._attack = None

    @staticmethod
    def _validate_coord(value: float) -> float:
        if not isinstance(value, (int, float)):
            raise TypeError("Coordinate must be numeric")
        return float(value)

    @staticmethod
    def _validate_health(value: float) -> float:
        if not isinstance(value, (int, float)):
            raise TypeError("Health must be numeric")
        if value < 0:
            raise ValueError("Health cannot be negative")
        return float(value)

    @staticmethod
    def _validate_speed(value: float) -> float:
        if not isinstance(value, (int, float)):
            raise TypeError("Speed must be numeric")
        if value < 0:
            raise ValueError("Speed cannot be negative")
        return float(value)

    @property
    def x(self) -> float:
        return self._x

    @x.setter
    def x(self, value: float) -> None:
        self._x = self._validate_coord(value)

    @property
    def y(self) -> float:
        return self._y

    @y.setter
    def y(self, value: float) -> None:
        self._y = self._validate_coord(value)

    @property
    def health(self) -> float:
        return self._health

    @health.setter
    def health(self, value: float) -> None:
        self._health = self._validate_health(value)

    @property
    def speed(self) -> float:
        return self._speed

    @speed.setter
    def speed(self, value: float) -> None:
        self._speed = self._validate_speed(value)

    @property
    def alive(self) -> bool:
        return self._alive

    @property
    def state(self) -> str:
        return self._state

    def set_patrol(self, patrol) -> None:
        """Attach patrol behavior."""
        self._patrol = patrol

    def set_aggro(self, aggro) -> None:
        """Attach aggro behavior."""
        self._aggro = aggro

    def set_attack(self, attack) -> None:
        """Attach attack behavior."""
        self._attack = attack

    def take_damage(self, amount: float) -> None:
        """Reduce health by amount, clamp at zero."""
        if not isinstance(amount, (int, float)):
            raise TypeError("Damage must be numeric")
        if amount < 0:
            raise ValueError("Damage cannot be negative")
        self._health = max(0.0, self._health - float(amount))
        if self._health == 0.0:
            self._alive = False
            self._state = "dead"

    def update(self, dt: float, player_pos: Optional[Tuple[float, float]] = None) -> None:
        """Update enemy state based on attached behaviors."""
        if not self._alive:
            return
        if not isinstance(dt, (int, float)):
            raise TypeError("dt must be numeric")
        if dt < 0:
            raise ValueError("dt cannot be negative")

        # Determine state via aggro first
        if self._aggro is not None and player_pos is not None:
            if self._aggro.is_aggroed(self._x, self._y, player_pos):
                self._state = "aggro"
            else:
                self._state = "patrol" if self._patrol is not None else "idle"

        # Execute behavior based on state
        if self._state == "patrol" and self._patrol is not None:
            self._patrol.update(self, dt)
        elif self._state == "aggro":
            if self._attack is not None:
                self._attack.update(self, dt, player_pos)
            # Optionally move toward player if speed > 0
            if player_pos is not None and self._speed > 0:
                self._move_toward(player_pos, dt)

    def _move_toward(self, target: Tuple[float, float], dt: float) -> None:
        """Simple linear movement toward target."""
        dx = target[0] - self._x
        dy = target[1] - self._y
        dist = (dx * dx + dy * dy) ** 0.5
        if dist > 0:
            step = self._speed * dt
            self._x += (dx / dist) * step
            self._y += (dy / dist) * step

    def respawn(self, x: float, y: float, health: float) -> None:
        """Reset enemy to given position and health."""
        self._x = self._validate_coord(x)
        self._y = self._validate_coord(y)
        self._health = self._validate_health(health)
        self._alive = True
        self._state = "idle"
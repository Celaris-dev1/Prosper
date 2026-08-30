"""Patrol behavior: moves between waypoints."""
from typing import List, Tuple


class PatrolBehavior:
    """Moves an enemy between a list of waypoints in a loop."""

    def __init__(self, waypoints: List[Tuple[float, float]], speed: float = 1.0) -> None:
        if not waypoints:
            raise ValueError("Waypoints list cannot be empty")
        self._waypoints = [self._validate_point(p) for p in waypoints]
        self._speed = self._validate_speed(speed)
        self._current_index = 0
        self._target_index = 1 if len(self._waypoints) > 1 else 0

    @staticmethod
    def _validate_point(point: Tuple[float, float]) -> Tuple[float, float]:
        if not isinstance(point, (tuple, list)) or len(point) != 2:
            raise TypeError("Waypoint must be a tuple of (x, y)")
        x, y = point
        if not isinstance(x, (int, float)) or not isinstance(y, (int, float)):
            raise TypeError("Waypoint coordinates must be numeric")
        return (float(x), float(y))

    @staticmethod
    def _validate_speed(value: float) -> float:
        if not isinstance(value, (int, float)):
            raise TypeError("Speed must be numeric")
        if value < 0:
            raise ValueError("Speed cannot be negative")
        return float(value)

    def update(self, enemy, dt: float) -> None:
        """Move enemy toward current target waypoint."""
        if len(self._waypoints) == 1:
            return  # No movement if only one waypoint

        target = self._waypoints[self._target_index]
        dx = target[0] - enemy.x
        dy = target[1] - enemy.y
        dist = (dx * dx + dy * dy) ** 0.5
        if dist < 0.1:
            # Reached waypoint, advance
            self._current_index = self._target_index
            self._target_index = (self._target_index + 1) % len(self._waypoints)
            return

        step = self._speed * dt
        enemy.x += (dx / dist) * step
        enemy.y += (dy / dist) * step
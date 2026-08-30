"""Aggro behavior: detects player within radius."""
from typing import Tuple


class AggroBehavior:
    """Checks if player is within aggro radius."""

    def __init__(self, radius: float = 100.0) -> None:
        self._radius = self._validate_radius(radius)

    @staticmethod
    def _validate_radius(value: float) -> float:
        if not isinstance(value, (int, float)):
            raise TypeError("Radius must be numeric")
        if value < 0:
            raise ValueError("Radius cannot be negative")
        return float(value)

    def is_aggroed(self, enemy_x: float, enemy_y: float, player_pos: Tuple[float, float]) -> bool:
        """Return True if player is within radius."""
        if not isinstance(player_pos, (tuple, list)) or len(player_pos) != 2:
            raise TypeError("player_pos must be a tuple of (x, y)")
        px, py = player_pos
        if not isinstance(px, (int, float)) or not isinstance(py, (int, float)):
            raise TypeError("Player coordinates must be numeric")
        dx = enemy_x - float(px)
        dy = enemy_y - float(py)
        return (dx * dx + dy * dy) <= (self._radius * self._radius)
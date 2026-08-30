"""Hazard module for combat system."""

from dataclasses import dataclass
from typing import Optional, Tuple

@dataclass
class Hazard:
    """Represents an environmental hazard in combat."""
    name: str
    damage: int
    area: Tuple[float, float, float, float]  # (x1, y1, x2, y2)
    duration: Optional[float] = None
    effect: Optional[str] = None

    def is_active(self, current_time: float) -> bool:
        """Check if hazard is still active."""
        if self.duration is None:
            return True
        return current_time < self.duration

    def intersects(self, point: Tuple[float, float]) -> bool:
        """Check if a point is within the hazard area."""
        x, y = point
        x1, y1, x2, y2 = self.area
        return x1 <= x <= x2 and y1 <= y <= y2
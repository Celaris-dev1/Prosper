"""Camera bounds for level scrolling."""
from dataclasses import dataclass


@dataclass(frozen=True)
class CameraBounds:
    """Defines the minimum and maximum camera positions in pixels."""
    min_x: float
    max_x: float
    min_y: float
    max_y: float

    def clamp(self, x: float, y: float) -> tuple[float, float]:
        """Clamp camera position to bounds."""
        cx = max(self.min_x, min(self.max_x, x))
        cy = max(self.min_y, min(self.max_y, y))
        return cx, cy

    def contains(self, x: float, y: float) -> bool:
        """Check if a point is within bounds."""
        return self.min_x <= x <= self.max_x and self.min_y <= y <= self.max_y
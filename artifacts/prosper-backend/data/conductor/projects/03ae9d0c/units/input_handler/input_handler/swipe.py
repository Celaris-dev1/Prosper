"""Touch/swipe gesture detection for the input handler."""
from typing import Optional, Tuple
from .keys import Direction

class SwipeDetector:
    """Detects swipe direction from touch start/end coordinates."""

    MIN_SWIPE_DISTANCE = 30  # pixels

    def __init__(self, min_distance: int = MIN_SWIPE_DISTANCE):
        self.min_distance = min_distance
        self._start: Optional[Tuple[float, float]] = None

    def start_touch(self, x: float, y: float) -> None:
        """Record the start of a touch."""
        self._start = (x, y)

    def end_touch(self, x: float, y: float) -> Optional[Direction]:
        """
        Process the end of a touch. Returns a Direction if a valid swipe
        occurred, otherwise None. Ignores touches that started outside the
        canvas (start is None) or that are too short.
        """
        if self._start is None:
            return None
        start_x, start_y = self._start
        self._start = None  # reset for next gesture

        dx = x - start_x
        dy = y - start_y
        distance = (dx * dx + dy * dy) ** 0.5
        if distance < self.min_distance:
            return None

        # Determine dominant axis
        if abs(dx) > abs(dy):
            return Direction.RIGHT if dx > 0 else Direction.LEFT
        else:
            return Direction.DOWN if dy > 0 else Direction.UP

    def cancel(self) -> None:
        """Cancel any in-progress swipe (e.g., on blur)."""
        self._start = None
"""Obstacle entity for the game."""
from dataclasses import dataclass


@dataclass
class Obstacle:
    """Represents a falling obstacle.

    Attributes:
        x: Horizontal position (left edge).
        y: Vertical position (top edge).
        width: Obstacle width.
        height: Obstacle height.
        speed: Fall speed in pixels per second.
    """

    x: float
    y: float
    width: float
    height: float
    speed: float

    def update(self, dt: float) -> None:
        """Move obstacle downward by speed * dt."""
        self.y += self.speed * dt

    def is_off_screen(self, screen_height: float) -> bool:
        """Return True if obstacle has moved past the bottom of the screen."""
        return self.y > screen_height
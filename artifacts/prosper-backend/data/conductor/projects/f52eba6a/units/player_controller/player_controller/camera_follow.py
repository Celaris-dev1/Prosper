"""
Camera follow logic with smoothing.
"""

from typing import Tuple


class CameraFollow:
    """
    Smoothly follows a target position.
    Uses exponential smoothing (lerp with factor based on delta).
    """

    def __init__(self, smoothing: float = 5.0, offset: Tuple[float, float] = (0.0, 0.0)):
        self.smoothing = smoothing
        self.offset = offset
        self.current_position = (0.0, 0.0)

    def update(self, target_position: Tuple[float, float], delta: float) -> Tuple[float, float]:
        """
        Update camera position toward target.
        Returns the new camera position.
        """
        if delta <= 0:
            return self.current_position

        # Apply offset to target
        desired_x = target_position[0] + self.offset[0]
        desired_y = target_position[1] + self.offset[1]

        # Exponential smoothing factor
        t = 1.0 - (self.smoothing ** -delta)
        new_x = self.current_position[0] + (desired_x - self.current_position[0]) * t
        new_y = self.current_position[1] + (desired_y - self.current_position[1]) * t

        self.current_position = (new_x, new_y)
        return self.current_position

    def snap_to(self, target_position: Tuple[float, float]) -> None:
        """Instantly set camera position to target + offset."""
        self.current_position = (
            target_position[0] + self.offset[0],
            target_position[1] + self.offset[1]
        )
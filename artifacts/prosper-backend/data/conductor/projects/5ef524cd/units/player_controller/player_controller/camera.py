"""Camera follow logic with smoothing."""
from __future__ import annotations
from .vector3 import Vector3

class Camera:
    """Tracks a target position with optional smoothing."""

    def __init__(
        self,
        offset: Vector3 = Vector3(0, 5, 10),
        smoothing: float = 5.0,
    ) -> None:
        self.offset = offset
        self.smoothing = smoothing
        self.position = Vector3()

    def update(self, target_position: Vector3, delta_time: float) -> None:
        """Move camera toward target + offset.

        Args:
            target_position: Position of the player.
            delta_time: Time since last update.
        """
        desired = target_position + self.offset
        if self.smoothing <= 0:
            self.position = desired
        else:
            t = 1.0 - math.exp(-self.smoothing * delta_time)
            self.position = self.position + (desired - self.position) * t
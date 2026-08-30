"""
Camera follow logic for the player.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Tuple


@dataclass
class CameraFollow:
    """
    Smoothly follows a target position with optional lerp.
    """
    target: Tuple[float, float] = (0.0, 0.0)
    position: Tuple[float, float] = (0.0, 0.0)
    lerp_factor: float = 0.1
    bounds: Tuple[float, float, float, float] = (0.0, 0.0, 10000.0, 10000.0)  # min_x, min_y, max_x, max_y

    def update(self, dt: float) -> None:
        """
        Update camera position toward target.
        dt must be positive.
        """
        if not isinstance(dt, (int, float)) or dt <= 0:
            raise ValueError("dt must be a positive number")

        tx, ty = self.target
        cx, cy = self.position

        # Linear interpolation
        nx = cx + (tx - cx) * self.lerp_factor
        ny = cy + (ty - cy) * self.lerp_factor

        # Clamp to bounds
        min_x, min_y, max_x, max_y = self.bounds
        nx = max(min_x, min(nx, max_x))
        ny = max(min_y, min(ny, max_y))

        self.position = (nx, ny)
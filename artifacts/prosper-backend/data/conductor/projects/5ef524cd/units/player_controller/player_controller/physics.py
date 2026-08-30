"""Simple physics: world bounds clamping."""
from __future__ import annotations
from .vector3 import Vector3

class Physics:
    """Applies world constraints to a position."""

    def __init__(self, world_size: Vector3 = Vector3(1000, 1000, 1000)) -> None:
        self.world_size = world_size

    def clamp_position(self, position: Vector3) -> Vector3:
        """Clamp position to world bounds (half-extents)."""
        half = self.world_size * 0.5
        x = max(-half.x, min(half.x, position.x))
        y = max(-half.y, min(half.y, position.y))
        z = max(-half.z, min(half.z, position.z))
        return Vector3(x, y, z)
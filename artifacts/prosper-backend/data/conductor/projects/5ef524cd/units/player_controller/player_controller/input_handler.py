"""Handles raw input and produces normalized movement direction."""
from __future__ import annotations
from .vector3 import Vector3

class InputHandler:
    """Converts raw key states into a normalized direction vector."""

    def __init__(self) -> None:
        self._keys: dict[str, bool] = {
            "forward": False,
            "backward": False,
            "left": False,
            "right": False,
            "up": False,
            "down": False,
        }

    def set_key(self, key: str, pressed: bool) -> None:
        """Set the state of a movement key.

        Args:
            key: One of 'forward', 'backward', 'left', 'right', 'up', 'down'.
            pressed: True if key is held down.

        Raises:
            ValueError: If key is not a valid movement key.
        """
        if key not in self._keys:
            raise ValueError(f"Invalid key: {key}")
        self._keys[key] = pressed

    def get_direction(self) -> Vector3:
        """Return normalized direction vector based on current key states."""
        x = 0.0
        y = 0.0
        z = 0.0
        if self._keys["forward"]:
            z -= 1.0
        if self._keys["backward"]:
            z += 1.0
        if self._keys["left"]:
            x -= 1.0
        if self._keys["right"]:
            x += 1.0
        if self._keys["up"]:
            y += 1.0
        if self._keys["down"]:
            y -= 1.0
        vec = Vector3(x, y, z)
        return vec.normalized()
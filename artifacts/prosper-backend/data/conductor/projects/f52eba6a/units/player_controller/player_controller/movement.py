"""
Movement physics for the hovervehicle.
Handles acceleration, friction, and velocity clamping.
"""

from dataclasses import dataclass
from typing import Tuple


@dataclass
class MovementConfig:
    """Configuration parameters for movement."""
    max_speed: float = 10.0
    acceleration: float = 20.0
    friction: float = 5.0
    turn_rate: float = 8.0  # Not used in this simple model, reserved for future


class MovementController:
    """
    Applies movement physics to a character body.
    The body is expected to have position and velocity attributes.
    """

    def __init__(self, config: MovementConfig = None):
        self.config = config or MovementConfig()
        self.velocity = (0.0, 0.0)

    def update(self, move_vector: Tuple[float, float], delta: float) -> Tuple[float, float]:
        """
        Update velocity based on input and delta time.
        Returns the new velocity.
        """
        if delta <= 0:
            return self.velocity

        # Desired velocity from input
        desired_vx = move_vector[0] * self.config.max_speed
        desired_vy = move_vector[1] * self.config.max_speed

        # Accelerate toward desired velocity
        vx, vy = self.velocity
        vx = self._approach(vx, desired_vx, self.config.acceleration * delta)
        vy = self._approach(vy, desired_vy, self.config.acceleration * delta)

        # Apply friction when no input
        if move_vector == (0.0, 0.0):
            vx = self._approach(vx, 0.0, self.config.friction * delta)
            vy = self._approach(vy, 0.0, self.config.friction * delta)

        # Clamp to max speed
        speed = (vx * vx + vy * vy) ** 0.5
        if speed > self.config.max_speed:
            scale = self.config.max_speed / speed
            vx *= scale
            vy *= scale

        self.velocity = (vx, vy)
        return self.velocity

    def move_body(self, body, delta: float) -> None:
        """
        Apply velocity to a body's position.
        The body must have a `position` attribute that is a mutable tuple/list.
        """
        if not hasattr(body, 'position'):
            raise AttributeError("Body must have a 'position' attribute")
        vx, vy = self.velocity
        body.position[0] += vx * delta
        body.position[1] += vy * delta

    @staticmethod
    def _approach(current: float, target: float, max_delta: float) -> float:
        """Move current toward target by at most max_delta."""
        if current < target:
            return min(current + max_delta, target)
        elif current > target:
            return max(current - max_delta, target)
        return current
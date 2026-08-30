"""Movement physics: acceleration, velocity, drag."""
from __future__ import annotations
from .vector3 import Vector3

class Movement:
    """Handles velocity and position updates based on input direction."""

    def __init__(
        self,
        acceleration: float = 10.0,
        max_speed: float = 50.0,
        drag: float = 0.1,
    ) -> None:
        self.acceleration = acceleration
        self.max_speed = max_speed
        self.drag = drag
        self.velocity = Vector3()
        self.position = Vector3()

    def update(self, direction: Vector3, delta_time: float) -> None:
        """Update velocity and position.

        Args:
            direction: Normalized input direction (zero if no input).
            delta_time: Time since last update in seconds.
        """
        if direction.magnitude() > 0:
            # Apply acceleration
            self.velocity += direction * (self.acceleration * delta_time)
            # Clamp to max speed
            if self.velocity.magnitude() > self.max_speed:
                self.velocity = self.velocity.normalized() * self.max_speed
        else:
            # Apply drag
            drag_factor = 1.0 - self.drag * delta_time
            if drag_factor < 0:
                drag_factor = 0.0
            self.velocity = self.velocity * drag_factor

        # Update position
        self.position += self.velocity * delta_time
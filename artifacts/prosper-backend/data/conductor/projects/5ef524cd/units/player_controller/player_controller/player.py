"""Player entity combining input, movement, physics."""
from __future__ import annotations
from .input_handler import InputHandler
from .movement import Movement
from .physics import Physics
from .vector3 import Vector3

class Player:
    """Represents a player-controlled ship."""

    def __init__(
        self,
        input_handler: InputHandler,
        movement: Movement,
        physics: Physics,
    ) -> None:
        self.input_handler = input_handler
        self.movement = movement
        self.physics = physics

    def update(self, delta_time: float) -> None:
        """Update player state for one frame."""
        direction = self.input_handler.get_direction()
        self.movement.update(direction, delta_time)
        # Apply physics constraints
        self.movement.position = self.physics.clamp_position(self.movement.position)

    @property
    def position(self) -> Vector3:
        return self.movement.position

    @property
    def velocity(self) -> Vector3:
        return self.movement.velocity
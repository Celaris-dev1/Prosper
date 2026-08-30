"""Orchestrates player, camera, and input."""
from __future__ import annotations
from .player import Player
from .camera import Camera
from .input_handler import InputHandler
from .movement import Movement
from .physics import Physics

class PlayerController:
    """High-level controller that ties together player and camera."""

    def __init__(
        self,
        input_handler: InputHandler | None = None,
        movement: Movement | None = None,
        physics: Physics | None = None,
        camera: Camera | None = None,
    ) -> None:
        self.input_handler = input_handler or InputHandler()
        self.movement = movement or Movement()
        self.physics = physics or Physics()
        self.camera = camera or Camera()
        self.player = Player(self.input_handler, self.movement, self.physics)

    def update(self, delta_time: float) -> None:
        """Update player and camera."""
        self.player.update(delta_time)
        self.camera.update(self.player.position, delta_time)

    def set_key(self, key: str, pressed: bool) -> None:
        """Forward key state to input handler."""
        self.input_handler.set_key(key, pressed)
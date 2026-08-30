from dataclasses import dataclass, field
from typing import Dict, Any, Optional
from .vector import Vector3
from .input_handler import InputHandler
from .animation_controller import AnimationController

class Player:
    def __init__(self, player_id: str, initial_position: Vector3 = None):
        self.player_id = player_id
        self.position = initial_position or Vector3()
        self.velocity = Vector3()
        self.rotation = Vector3()  # euler angles
        self.move_speed = 16.0  # studs per second
        self.jump_force = 50.0
        self.gravity = Vector3(0, -196.2, 0)  # Roblox gravity
        self.is_grounded = True
        self.input_handler = InputHandler()
        self.animation_controller = AnimationController()
        self.network_sync = None  # will be set later
        self.last_update_time = 0.0

    def apply_input(self, input_state: Dict[str, bool], delta_time: float):
        """Apply player input to movement."""
        # Validate input state
        if not isinstance(input_state, dict):
            raise ValueError("input_state must be a dict")
        # Sanitize keys
        allowed_keys = {"forward", "backward", "left", "right", "jump"}
        for key in input_state:
            if key not in allowed_keys:
                raise ValueError(f"Invalid input key: {key}")
        self.input_handler.update(input_state)
        move_direction = self.input_handler.get_move_direction()
        # Normalize direction
        if move_direction.magnitude() > 0:
            move_direction = move_direction.normalized()
        # Apply horizontal movement
        horizontal_velocity = move_direction * self.move_speed
        self.velocity.x = horizontal_velocity.x
        self.velocity.z = horizontal_velocity.z
        # Jump
        if self.input_handler.is_jump_pressed() and self.is_grounded:
            self.velocity.y = self.jump_force
            self.is_grounded = False
        # Apply gravity
        self.velocity += self.gravity * delta_time
        # Update position
        self.position += self.velocity * delta_time
        # Simple ground check (y <= 0)
        if self.position.y <= 0:
            self.position.y = 0
            self.velocity.y = 0
            self.is_grounded = True
        # Update animation state
        self.animation_controller.update(self)

    def serialize(self) -> Dict[str, Any]:
        """Serialize player state for network transmission."""
        return {
            "player_id": self.player_id,
            "position": self.position.to_dict(),
            "velocity": self.velocity.to_dict(),
            "rotation": self.rotation.to_dict(),
            "is_grounded": self.is_grounded,
            "animation_state": self.animation_controller.current_state
        }

    @classmethod
    def deserialize(cls, data: Dict[str, Any]) -> "Player":
        """Create a Player from serialized data."""
        player = cls(data["player_id"])
        player.position = Vector3.from_dict(data["position"])
        player.velocity = Vector3.from_dict(data["velocity"])
        player.rotation = Vector3.from_dict(data["rotation"])
        player.is_grounded = data["is_grounded"]
        player.animation_controller.current_state = data["animation_state"]
        return player
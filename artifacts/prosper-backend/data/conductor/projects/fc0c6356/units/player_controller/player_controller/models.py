"""Data models for the Player Controller service."""
from dataclasses import dataclass, field
from typing import Dict, Optional
from enum import Enum


class MovementState(str, Enum):
    IDLE = "idle"
    WALKING = "walking"
    RUNNING = "running"
    JUMPING = "jumping"
    FALLING = "falling"


class AnimationState(str, Enum):
    IDLE = "idle"
    WALK = "walk"
    RUN = "run"
    JUMP = "jump"
    FALL = "fall"
    LAND = "land"


@dataclass
class InputData:
    """Sanitized player input from the client."""
    move_vector: tuple = (0.0, 0.0, 0.0)  # (x, y, z) normalized
    jump_pressed: bool = False
    sprint_pressed: bool = False
    timestamp: float = 0.0

    def __post_init__(self):
        # Clamp move vector to [-1, 1] and normalize if magnitude > 1
        x, y, z = self.move_vector
        mag = (x * x + y * y + z * z) ** 0.5
        if mag > 1.0:
            x, y, z = x / mag, y / mag, z / mag
        self.move_vector = (max(-1.0, min(1.0, x)),
                            max(-1.0, min(1.0, y)),
                            max(-1.0, min(1.0, z)))


@dataclass
class PlayerState:
    """Current state of a player."""
    player_id: str
    position: tuple = (0.0, 0.0, 0.0)
    velocity: tuple = (0.0, 0.0, 0.0)
    movement_state: MovementState = MovementState.IDLE
    animation_state: AnimationState = AnimationState.IDLE
    health: float = 100.0
    last_input: Optional[InputData] = None
    last_update_time: float = 0.0
    metadata: Dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        return {
            "player_id": self.player_id,
            "position": list(self.position),
            "velocity": list(self.velocity),
            "movement_state": self.movement_state.value,
            "animation_state": self.animation_state.value,
            "health": self.health,
            "last_update_time": self.last_update_time,
            "metadata": self.metadata,
        }
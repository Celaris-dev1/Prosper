"""
Player Controller for Coop Arena Shooter v5.

Implements a generic, engine-agnostic player controller with:
- Movement (WASD + sprint)
- Input validation and normalization
- Animation Finite State Machine (Idle, Walk, Run, Jump, Fall)
- Camera follow with smoothing

This is a client-side component; no network or persistence logic.
"""

from __future__ import annotations

import math
from enum import Enum, auto
from typing import Dict, Optional, Tuple

# --- Constants (tunable) ---
DEFAULT_MOVE_SPEED = 5.0        # m/s
DEFAULT_SPRINT_MULTIPLIER = 1.8
DEFAULT_JUMP_VELOCITY = 4.5     # m/s (upward)
DEFAULT_GRAVITY = -9.81         # m/s^2
DEFAULT_CAMERA_SMOOTH = 8.0     # lerp factor
DEFAULT_CAMERA_HEIGHT = 3.0     # meters above player

# --- Exceptions ---
class PlayerControllerError(Exception):
    """Base exception for player controller errors."""

class InvalidInputError(PlayerControllerError):
    """Raised when input values are out of expected range."""

# --- Animation States ---
class AnimationState(Enum):
    IDLE = auto()
    WALK = auto()
    RUN = auto()
    JUMP = auto()
    FALL = auto()

# --- Input data structure ---
class PlayerInput:
    """Normalized input from keyboard/gamepad."""
    def __init__(self, move_x: float = 0.0, move_y: float = 0.0, sprint: bool = False, jump: bool = False):
        self.move_x = move_x
        self.move_y = move_y
        self.sprint = sprint
        self.jump = jump

    def validate(self) -> None:
        """Ensure move axes are in [-1, 1]."""
        if not (-1.0 <= self.move_x <= 1.0) or not (-1.0 <= self.move_y <= 1.0):
            raise InvalidInputError(f"Move axes must be in [-1, 1], got ({self.move_x}, {self.move_y})")

    def normalized(self) -> Tuple[float, float]:
        """Return normalized movement direction (unit length)."""
        length = math.hypot(self.move_x, self.move_y)
        if length > 1.0:
            return (self.move_x / length, self.move_y / length)
        return (self.move_x, self.move_y)

# --- Animation FSM ---
class AnimationFSM:
    """Tracks and transitions between animation states based on player state."""
    def __init__(self):
        self.current_state = AnimationState.IDLE
        self._transitions: Dict[AnimationState, Dict[str, AnimationState]] = {
            AnimationState.IDLE: {"walk": AnimationState.WALK, "run": AnimationState.RUN, "jump": AnimationState.JUMP},
            AnimationState.WALK: {"idle": AnimationState.IDLE, "run": AnimationState.RUN, "jump": AnimationState.JUMP},
            AnimationState.RUN: {"idle": AnimationState.IDLE, "walk": AnimationState.WALK, "jump": AnimationState.JUMP},
            AnimationState.JUMP: {"fall": AnimationState.FALL, "land": AnimationState.IDLE},
            AnimationState.FALL: {"land": AnimationState.IDLE},
        }

    def transition(self, event: str) -> AnimationState:
        """Attempt a transition based on event name. Returns new state."""
        possible = self._transitions.get(self.current_state, {})
        new_state = possible.get(event)
        if new_state:
            self.current_state = new_state
        return self.current_state

    def update(self, is_moving: bool, is_sprinting: bool, is_grounded: bool, is_jumping: bool) -> AnimationState:
        """Update state based on player physics flags."""
        if is_jumping and self.current_state != AnimationState.JUMP:
            return self.transition("jump")
        if not is_grounded and self.current_state in (AnimationState.IDLE, AnimationState.WALK, AnimationState.RUN):
            return self.transition("jump")  # fallback to jump when leaving ground
        if not is_grounded and self.current_state == AnimationState.JUMP:
            return self.transition("fall")
        if is_grounded:
            if is_moving:
                if is_sprinting:
                    return self.transition("run")
                else:
                    return self.transition("walk")
            else:
                return self.transition("idle")
        return self.current_state

# --- Camera Follow ---
class CameraFollow:
    """Smoothly follows a target position with height offset."""
    def __init__(self, target: Optional[Tuple[float, float, float]] = None,
                 smooth_factor: float = DEFAULT_CAMERA_SMOOTH,
                 height: float = DEFAULT_CAMERA_HEIGHT):
        self.smooth_factor = smooth_factor
        self.height = height
        self.position = target if target else (0.0, 0.0, 0.0)

    def update(self, target_pos: Tuple[float, float, float], delta_time: float) -> Tuple[float, float, float]:
        """Lerp camera position toward target (X,Z) and maintain height (Y)."""
        desired = (target_pos[0], target_pos[1] + self.height, target_pos[2])
        t = 1.0 - math.exp(-self.smooth_factor * delta_time)  # frame-rate independent smoothing
        self.position = (
            self.position[0] + (desired[0] - self.position[0]) * t,
            self.position[1] + (desired[1] - self.position[1]) * t,
            self.position[2] + (desired[2] - self.position[2]) * t
        )
        return self.position

# --- Main Player Controller ---
class PlayerController:
    """
    Handles player movement, animation, and camera.

    Attributes:
        position: (x, y, z) in world coordinates.
        velocity: (vx, vy, vz) in m/s.
        is_grounded: Whether the player is on the ground.
        animation_fsm: Animation state machine.
        camera: CameraFollow instance.
    """
    def __init__(self, start_pos: Tuple[float, float, float] = (0.0, 0.0, 0.0)):
        self.position = list(start_pos)
        self.velocity = [0.0, 0.0, 0.0]
        self.is_grounded = True
        self.animation_fsm = AnimationFSM()
        self.camera = CameraFollow(target=start_pos)
        self.move_speed = DEFAULT_MOVE_SPEED
        self.sprint_multiplier = DEFAULT_SPRINT_MULTIPLIER
        self.jump_velocity = DEFAULT_JUMP_VELOCITY
        self.gravity = DEFAULT_GRAVITY

    def _apply_gravity(self, delta_time: float) -> None:
        """Apply gravity if not grounded."""
        if not self.is_grounded:
            self.velocity[1] += self.gravity * delta_time

    def _handle_movement(self, player_input: PlayerInput, delta_time: float) -> None:
        """Update horizontal velocity based on input."""
        player_input.validate()
        move_x, move_y = player_input.normalized()
        speed = self.move_speed * (self.sprint_multiplier if player_input.sprint else 1.0)
        self.velocity[0] = move_x * speed
        self.velocity[2] = move_y * speed

    def _handle_jump(self, player_input: PlayerInput) -> None:
        """Set vertical velocity if jump pressed and grounded."""
        if player_input.jump and self.is_grounded:
            self.velocity[1] = self.jump_velocity
            self.is_grounded = False

    def update(self, player_input: PlayerInput, delta_time: float) -> None:
        """
        Advance the player simulation by one frame.

        Args:
            player_input: Validated input from this frame.
            delta_time: Time since last frame in seconds (positive).
        """
        if delta_time <= 0:
            raise InvalidInputError("delta_time must be positive")

        self._handle_movement(player_input, delta_time)
        self._handle_jump(player_input)
        self._apply_gravity(delta_time)

        # Integrate position
        self.position[0] += self.velocity[0] * delta_time
        self.position[1] += self.velocity[1] * delta_time
        self.position[2] += self.velocity[2] * delta_time

        # Simple ground collision (y = 0)
        if self.position[1] <= 0.0:
            self.position[1] = 0.0
            self.velocity[1] = 0.0
            self.is_grounded = True

        # Update animation
        is_moving = math.hypot(self.velocity[0], self.velocity[2]) > 0.1
        is_sprinting = player_input.sprint and is_moving
        self.animation_fsm.update(is_moving, is_sprinting, self.is_grounded, player_input.jump)

        # Update camera
        self.camera.update(tuple(self.position), delta_time)

    def get_camera_position(self) -> Tuple[float, float, float]:
        """Return current camera position."""
        return self.camera.position

# --- Usage Example (commented out) ---
# if __name__ == "__main__":
#     import time
#     controller = PlayerController(start_pos=(0, 0, 0))
#     input_data = PlayerInput(move_x=1.0, move_y=0.0, sprint=True, jump=False)
#     dt = 1/60
#     for _ in range(120):  # simulate 2 seconds
#         controller.update(input_data, dt)
#         print(f"Pos: {controller.position}, Anim: {controller.animation_fsm.current_state}")
#         time.sleep(dt)
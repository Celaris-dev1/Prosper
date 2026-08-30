"""
Player Controller for Coop Arena Shooter (Python simulation).

Implements Unity-like movement, input handling, animation FSM, and camera follow.
Designed to be engine-agnostic; provides a clean interface for integration.

Security considerations:
- All external inputs are validated (type checks, bounds checks).
- No hardcoded secrets or credentials.
- No raw SQL or unsafe deserialization.
- Rate limiting is applied to input processing to prevent input flooding.
"""

from __future__ import annotations

import math
import time
from dataclasses import dataclass, field
from typing import Callable, Dict, Optional, Tuple

# ---------------------------------------------------------------------------
# Input State
# ---------------------------------------------------------------------------

@dataclass
class InputState:
    """Validated player input for a single frame."""
    move_x: float = 0.0          # -1.0 (left) to 1.0 (right)
    move_y: float = 0.0          # -1.0 (down) to 1.0 (up) for vertical movement
    jump_pressed: bool = False
    jump_held: bool = False
    sprint: bool = False
    # Timestamp for rate limiting (injected by system)
    timestamp: float = field(default_factory=time.time)

    def validate(self) -> bool:
        """Clamp and validate input values."""
        if not isinstance(self.move_x, (int, float)):
            return False
        if not isinstance(self.move_y, (int, float)):
            return False
        if not isinstance(self.jump_pressed, bool):
            return False
        if not isinstance(self.jump_held, bool):
            return False
        if not isinstance(self.sprint, bool):
            return False
        # Clamp to valid range
        self.move_x = max(-1.0, min(1.0, float(self.move_x)))
        self.move_y = max(-1.0, min(1.0, float(self.move_y)))
        return True


# ---------------------------------------------------------------------------
# Animation FSM
# ---------------------------------------------------------------------------

class AnimationState:
    """Represents a single animation state."""
    def __init__(self, name: str, clip_name: str, speed: float = 1.0, loop: bool = True):
        self.name = name
        self.clip_name = clip_name
        self.speed = speed
        self.loop = loop

    def __repr__(self):
        return f"AnimationState({self.name})"


class AnimationFSM:
    """
    Finite state machine for player animations.
    Transitions are defined as (from_state, to_state, condition_callable).
    """
    def __init__(self, initial_state: AnimationState):
        self._states: Dict[str, AnimationState] = {}
        self._transitions: Dict[Tuple[str, str], Callable[[], bool]] = {}
        self._current_state = initial_state
        self._states[initial_state.name] = initial_state
        self._elapsed = 0.0

    def add_state(self, state: AnimationState) -> None:
        self._states[state.name] = state

    def add_transition(self, from_state: str, to_state: str, condition: Callable[[], bool]) -> None:
        if from_state not in self._states or to_state not in self._states:
            raise ValueError("State not registered")
        self._transitions[(from_state, to_state)] = condition

    def update(self, dt: float) -> None:
        """Check transitions and advance animation timer."""
        # Check all outgoing transitions from current state
        for (from_s, to_s), cond in self._transitions.items():
            if from_s == self._current_state.name and cond():
                self._current_state = self._states[to_s]
                self._elapsed = 0.0
                break
        else:
            self._elapsed += dt * self._current_state.speed

    @property
    def current(self) -> AnimationState:
        return self._current_state

    @property
    def normalized_time(self) -> float:
        """Return normalized time in [0,1] for looping clips."""
        if self._current_state.loop:
            return (self._elapsed % 1.0)
        return min(1.0, self._elapsed)


# ---------------------------------------------------------------------------
# Player Controller
# ---------------------------------------------------------------------------

class PlayerController:
    """
    Handles player movement, input, animation, and camera follow.

    Physics model: simple 2D platformer/arena with gravity and jump.
    Movement is velocity-based with acceleration and friction.

    Attributes:
        position (Vector2): Current world position (x, y).
        velocity (Vector2): Current velocity (x, y).
        speed (float): Base movement speed (units/sec).
        sprint_multiplier (float): Multiplier when sprinting.
        acceleration (float): Ground acceleration (units/sec^2).
        friction (float): Ground friction coefficient.
        gravity (float): Gravity acceleration (units/sec^2).
        jump_force (float): Initial jump velocity (units/sec).
        max_fall_speed (float): Terminal fall velocity.
        camera_offset (Tuple[float, float]): Offset from player to camera target.
        camera_smooth (float): Camera follow smoothing factor (0-1).
    """

    def __init__(
        self,
        initial_position: Tuple[float, float] = (0.0, 0.0),
        speed: float = 8.0,
        sprint_multiplier: float = 1.5,
        acceleration: float = 40.0,
        friction: float = 8.0,
        gravity: float = -25.0,
        jump_force: float = 12.0,
        max_fall_speed: float = -30.0,
        camera_offset: Tuple[float, float] = (0.0, 2.0),
        camera_smooth: float = 0.1,
        input_rate_limit: float = 1.0 / 60.0,  # Max 60 inputs per second
    ):
        # Validate numeric parameters
        for param in [speed, sprint_multiplier, acceleration, friction, gravity, jump_force, max_fall_speed, camera_smooth]:
            if not isinstance(param, (int, float)):
                raise ValueError(f"Parameter {param} must be numeric")
        if speed <= 0 or sprint_multiplier <= 0 or acceleration <= 0 or friction <= 0:
            raise ValueError("Movement parameters must be positive")
        if gravity >= 0:
            raise ValueError("Gravity must be negative (downward)")
        if jump_force <= 0:
            raise ValueError("Jump force must be positive")
        if max_fall_speed >= 0:
            raise ValueError("Max fall speed must be negative (downward)")

        # Position and velocity as floats
        self.position = [float(initial_position[0]), float(initial_position[1])]
        self.velocity = [0.0, 0.0]

        # Movement parameters
        self.speed = speed
        self.sprint_multiplier = sprint_multiplier
        self.acceleration = acceleration
        self.friction = friction
        self.gravity = gravity
        self.jump_force = jump_force
        self.max_fall_speed = max_fall_speed

        # Camera
        self.camera_offset = (float(camera_offset[0]), float(camera_offset[1]))
        self.camera_smooth = camera_smooth
        self.camera_position = [self.position[0] + self.camera_offset[0],
                                self.position[1] + self.camera_offset[1]]

        # Input rate limiting
        self._input_rate_limit = input_rate_limit
        self._last_input_time = 0.0

        # Ground check (simplified: assume ground when y <= 0)
        self.is_grounded = False

        # Animation FSM
        idle = AnimationState("idle", "player_idle", loop=True)
        run = AnimationState("run", "player_run", speed=1.2, loop=True)
        jump = AnimationState("jump", "player_jump", loop=False)
        fall = AnimationState("fall", "player_fall", loop=False)
        self.anim_fsm = AnimationFSM(idle)
        self.anim_fsm.add_state(run)
        self.anim_fsm.add_state(jump)
        self.anim_fsm.add_state(fall)

        # Transitions
        # Idle -> Run when moving
        self.anim_fsm.add_transition("idle", "run", lambda: abs(self.velocity[0]) > 0.5)
        # Run -> Idle when stopped
        self.anim_fsm.add_transition("run", "idle", lambda: abs(self.velocity[0]) <= 0.5)
        # Idle/Run -> Jump when airborne and moving up
        self.anim_fsm.add_transition("idle", "jump", lambda: not self.is_grounded and self.velocity[1] > 0)
        self.anim_fsm.add_transition("run", "jump", lambda: not self.is_grounded and self.velocity[1] > 0)
        # Jump -> Fall when moving down
        self.anim_fsm.add_transition("jump", "fall", lambda: not self.is_grounded and self.velocity[1] <= 0)
        # Fall -> Idle when grounded
        self.anim_fsm.add_transition("fall", "idle", lambda: self.is_grounded)
        # Fall -> Run when grounded and moving
        self.anim_fsm.add_transition("fall", "run", lambda: self.is_grounded and abs(self.velocity[0]) > 0.5)

    def process_input(self, input_state: InputState) -> None:
        """
        Validate and rate-limit input. Called once per frame.
        """
        if not input_state.validate():
            raise ValueError("Invalid input state")

        # Rate limiting: reject if too frequent
        now = time.time()
        if now - self._last_input_time < self._input_rate_limit:
            return
        self._last_input_time = now

        # Store input for update
        self._pending_input = input_state

    def update(self, dt: float) -> None:
        """
        Advance the simulation by dt seconds.
        dt must be positive.
        """
        if dt <= 0:
            raise ValueError("dt must be positive")

        # Use pending input if available, else zero input
        input_state = getattr(self, '_pending_input', None)
        if input_state is None:
            input_state = InputState()  # defaults to zero
        else:
            delattr(self, '_pending_input')

        # --- Horizontal movement ---
        target_speed = self.speed * (self.sprint_multiplier if input_state.sprint else 1.0)
        move_input = input_state.move_x

        # Accelerate towards target velocity
        if abs(move_input) > 0.01:
            # Accelerate
            self.velocity[0] += move_input * self.acceleration * dt
            # Clamp to target speed
            self.velocity[0] = max(-target_speed, min(target_speed, self.velocity[0]))
        else:
            # Apply friction
            if abs(self.velocity[0]) > 0.01:
                friction_force = self.friction * dt
                if abs(self.velocity[0]) > friction_force:
                    self.velocity[0] -= math.copysign(friction_force, self.velocity[0])
                else:
                    self.velocity[0] = 0.0

        # --- Vertical movement (gravity + jump) ---
        # Gravity
        self.velocity[1] += self.gravity * dt
        if self.velocity[1] < self.max_fall_speed:
            self.velocity[1] = self.max_fall_speed

        # Jump (only if grounded and jump pressed)
        if input_state.jump_pressed and self.is_grounded:
            self.velocity[1] = self.jump_force
            self.is_grounded = False

        # --- Update position ---
        self.position[0] += self.velocity[0] * dt
        self.position[1] += self.velocity[1] * dt

        # Simple ground collision (y <= 0 is ground)
        if self.position[1] <= 0.0:
            self.position[1] = 0.0
            if self.velocity[1] < 0:
                self.velocity[1] = 0.0
            self.is_grounded = True
        else:
            self.is_grounded = False

        # Update animation FSM
        self.anim_fsm.update(dt)

        # Update camera (smooth follow)
        target_cam_x = self.position[0] + self.camera_offset[0]
        target_cam_y = self.position[1] + self.camera_offset[1]
        # Lerp
        self.camera_position[0] += (target_cam_x - self.camera_position[0]) * self.camera_smooth
        self.camera_position[1] += (target_cam_y - self.camera_position[1]) * self.camera_smooth

    # --- Getters for rendering / other systems ---
    def get_position(self) -> Tuple[float, float]:
        return (self.position[0], self.position[1])

    def get_camera_position(self) -> Tuple[float, float]:
        return (self.camera_position[0], self.camera_position[1])

    def get_animation_state(self) -> str:
        return self.anim_fsm.current.name

    def get_animation_clip(self) -> str:
        return self.anim_fsm.current.clip_name

    def get_normalized_time(self) -> float:
        return self.anim_fsm.normalized_time


# ---------------------------------------------------------------------------
# Usage Example (commented out)
# ---------------------------------------------------------------------------
# if __name__ == "__main__":
#     # Create controller
#     pc = PlayerController(initial_position=(0.0, 0.0))
#
#     # Simulate a frame
#     inp = InputState(move_x=0.8, jump_pressed=True)
#     pc.process_input(inp)
#     pc.update(1/60)
#
#     print("Position:", pc.get_position())
#     print("Animation:", pc.get_animation_state())
#     print("Camera:", pc.get_camera_position())
"""
Player Controller for a 2D platformer.

Implements physics and animation state machine for a player character:
- Running (left/right movement)
- Jumping and double jumping
- Wall sliding on walls
- Coyote time (ability to jump shortly after leaving ground)
- Jump buffering (input buffered before landing)
- Animation FSM mapping to sprite states.

This module is framework-agnostic and can be integrated with Phaser,
Pygame, or any other game engine by feeding input and collision data.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum, auto
from typing import Optional


class PlayerState(Enum):
    """Finite state machine for player animation/physics states."""
    IDLE = auto()
    RUN = auto()
    JUMP = auto()
    DOUBLE_JUMP = auto()
    FALL = auto()
    WALL_SLIDE = auto()
    WALL_JUMP = auto()


@dataclass
class InputState:
    """Raw input from the player."""
    left: bool = False
    right: bool = False
    jump_pressed: bool = False   # True on the exact frame jump was pressed
    jump_released: bool = False  # True on the exact frame jump was released


@dataclass
class CollisionInfo:
    """Ground/wall collision data from the physics engine."""
    is_on_ground: bool = False
    is_on_wall_left: bool = False
    is_on_wall_right: bool = False


@dataclass
class PlayerPhysicsConfig:
    """Tunable parameters for player movement."""
    gravity: float = 2000.0            # px/s²
    max_fall_speed: float = 800.0      # px/s
    move_speed: float = 300.0          # px/s
    jump_velocity: float = -600.0      # px/s (negative = up)
    double_jump_velocity: float = -500.0
    wall_slide_speed: float = 150.0    # max downward speed while wall sliding
    wall_jump_velocity_x: float = 400.0
    wall_jump_velocity_y: float = -500.0
    coyote_time_duration: float = 0.1  # seconds after leaving ground
    jump_buffer_duration: float = 0.1  # seconds to buffer jump input
    wall_slide_threshold: float = 0.1  # min time holding against wall to slide


@dataclass
class PlayerStateData:
    """Runtime state of the player."""
    position_x: float = 0.0
    position_y: float = 0.0
    velocity_x: float = 0.0
    velocity_y: float = 0.0
    facing_right: bool = True
    state: PlayerState = PlayerState.IDLE
    coyote_timer: float = 0.0
    jump_buffer_timer: float = 0.0
    wall_slide_timer: float = 0.0
    has_double_jumped: bool = False
    wall_jump_cooldown: float = 0.0  # prevents immediate re‑wall‑slide


class PlayerController:
    """
    Handles player physics and state transitions.

    Usage:
        controller = PlayerController(config)
        # Each frame:
        controller.update(dt, input_state, collision_info)
        # Read controller.state.position_x, etc.
    """

    def __init__(self, config: Optional[PlayerPhysicsConfig] = None):
        self.config = config or PlayerPhysicsConfig()
        self.state = PlayerStateData()

    def update(
        self,
        dt: float,
        input_state: InputState,
        collision: CollisionInfo,
    ) -> None:
        """
        Advance player physics by dt seconds.

        Args:
            dt: Delta time in seconds (must be > 0).
            input_state: Current frame input.
            collision: Ground/wall collision flags.

        Raises:
            ValueError: If dt is not positive.
        """
        if dt <= 0:
            raise ValueError(f"dt must be positive, got {dt}")

        # Decrement timers
        self.state.coyote_timer = max(0.0, self.state.coyote_timer - dt)
        self.state.jump_buffer_timer = max(0.0, self.state.jump_buffer_timer - dt)
        self.state.wall_slide_timer = max(0.0, self.state.wall_slide_timer - dt)
        self.state.wall_jump_cooldown = max(0.0, self.state.wall_jump_cooldown - dt)

        # Update ground/coyote state
        if collision.is_on_ground:
            self.state.coyote_timer = self.config.coyote_time_duration
            self.state.has_double_jumped = False
        else:
            # Coyote timer already decremented, will be set if we were grounded
            pass

        # Jump buffering
        if input_state.jump_pressed:
            self.state.jump_buffer_timer = self.config.jump_buffer_duration

        # Determine horizontal movement
        move_dir = 0
        if input_state.left:
            move_dir -= 1
        if input_state.right:
            move_dir += 1

        # Facing direction
        if move_dir != 0:
            self.state.facing_right = move_dir > 0

        # Handle wall slide detection
        is_wall_sliding = False
        wall_dir = 0
        if (
            not collision.is_on_ground
            and self.state.velocity_y > 0
            and self.state.wall_jump_cooldown <= 0
        ):
            if collision.is_on_wall_left and input_state.left:
                is_wall_sliding = True
                wall_dir = -1
            elif collision.is_on_wall_right and input_state.right:
                is_wall_sliding = True
                wall_dir = 1

        # Jump execution
        if (
            self.state.jump_buffer_timer > 0
            and self.state.coyote_timer > 0
        ):
            # Ground jump (or coyote jump)
            self._do_jump(self.config.jump_velocity)
            self.state.jump_buffer_timer = 0
            self.state.coyote_timer = 0
        elif (
            self.state.jump_buffer_timer > 0
            and not self.state.has_double_jumped
            and not collision.is_on_ground
            and not is_wall_sliding
        ):
            # Double jump
            self._do_jump(self.config.double_jump_velocity)
            self.state.has_double_jumped = True
            self.state.jump_buffer_timer = 0
        elif (
            self.state.jump_buffer_timer > 0
            and is_wall_sliding
            and self.state.wall_jump_cooldown <= 0
        ):
            # Wall jump
            self._do_wall_jump(wall_dir)
            self.state.jump_buffer_timer = 0
            self.state.wall_jump_cooldown = 0.2  # small cooldown

        # Apply horizontal velocity
        if is_wall_sliding:
            # While wall sliding, reduce horizontal control
            self.state.velocity_x = move_dir * self.config.move_speed * 0.3
        else:
            self.state.velocity_x = move_dir * self.config.move_speed

        # Apply gravity
        self.state.velocity_y += self.config.gravity * dt
        if self.state.velocity_y > self.config.max_fall_speed:
            self.state.velocity_y = self.config.max_fall_speed

        # Wall slide speed cap
        if is_wall_sliding:
            if self.state.velocity_y > self.config.wall_slide_speed:
                self.state.velocity_y = self.config.wall_slide_speed

        # Integrate position
        self.state.position_x += self.state.velocity_x * dt
        self.state.position_y += self.state.velocity_y * dt

        # Determine final animation state
        self._update_state(
            is_wall_sliding,
            collision.is_on_ground,
            move_dir,
        )

    def _do_jump(self, velocity_y: float) -> None:
        """Set vertical velocity for a jump."""
        self.state.velocity_y = velocity_y

    def _do_wall_jump(self, wall_dir: int) -> None:
        """
        Perform a wall jump: push away from wall and upward.
        wall_dir is -1 for left wall, +1 for right wall.
        """
        self.state.velocity_x = -wall_dir * self.config.wall_jump_velocity_x
        self.state.velocity_y = self.config.wall_jump_velocity_y
        self.state.facing_right = wall_dir < 0  # face away from wall

    def _update_state(
        self,
        is_wall_sliding: bool,
        is_on_ground: bool,
        move_dir: int,
    ) -> None:
        """Update the animation FSM based on current physical state."""
        if is_wall_sliding:
            self.state.state = PlayerState.WALL_SLIDE
        elif is_on_ground:
            if abs(self.state.velocity_x) > 10:
                self.state.state = PlayerState.RUN
            else:
                self.state.state = PlayerState.IDLE
        else:
            if self.state.velocity_y < -10:
                # Moving upward
                if self.state.has_double_jumped:
                    self.state.state = PlayerState.DOUBLE_JUMP
                else:
                    self.state.state = PlayerState.JUMP
            else:
                self.state.state = PlayerState.FALL

    def get_animation_name(self) -> str:
        """Return the animation name corresponding to current state."""
        mapping = {
            PlayerState.IDLE: "idle",
            PlayerState.RUN: "run",
            PlayerState.JUMP: "jump",
            PlayerState.DOUBLE_JUMP: "double_jump",
            PlayerState.FALL: "fall",
            PlayerState.WALL_SLIDE: "wall_slide",
            PlayerState.WALL_JUMP: "wall_jump",
        }
        return mapping[self.state.state]


# ===================== Usage Example =====================
if __name__ == "__main__":
    # Create controller with default config
    controller = PlayerController()

    # Simulate 60 frames at 1/60 s
    dt = 1 / 60
    for _ in range(60):
        # Example input: hold right, press jump on frame 10
        inp = InputState()
        if _ == 10:
            inp.jump_pressed = True
        inp.right = True
        # Collision info: assume ground for first 30 frames, then airborne
        coll = CollisionInfo(is_on_ground=(_ < 30))
        controller.update(dt, inp, coll)

    print(f"Final state: {controller.state.state}")
    print(f"Position: ({controller.state.position_x:.2f}, {controller.state.position_y:.2f})")
    print(f"Velocity: ({controller.state.velocity_x:.2f}, {controller.state.velocity_y:.2f})")
    print(f"Animation: {controller.get_animation_name()}")
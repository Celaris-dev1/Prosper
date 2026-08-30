"""Player controller logic for Phaser platformer."""
from dataclasses import dataclass
from typing import Optional
from .physics import PhysicsConfig, apply_gravity, apply_friction, accelerate
from .states import PlayerState

@dataclass
class PlayerInput:
    """Player input state for a single frame."""
    left: bool = False
    right: bool = False
    jump_pressed: bool = False  # edge-triggered
    jump_held: bool = False

@dataclass
class CollisionInfo:
    """Collision flags from the game engine."""
    on_ground: bool = False
    on_wall_left: bool = False
    on_wall_right: bool = False

class PlayerController:
    """Handles player movement, physics, and animation state."""

    def __init__(self, x: float = 0.0, y: float = 0.0,
                 width: float = 32.0, height: float = 48.0,
                 config: Optional[PhysicsConfig] = None):
        self.x = x
        self.y = y
        self.width = width
        self.height = height
        self.config = config or PhysicsConfig()
        self.vx = 0.0
        self.vy = 0.0
        self.state = PlayerState.IDLE
        self._jumps_used = 0
        self._coyote_timer = 0.0
        self._was_on_ground = False
        self._wall_dir = 0  # -1 left, 1 right, 0 none

    def update(self, input: PlayerInput, collision: CollisionInfo, delta_time: float) -> None:
        """Advance player state by one frame."""
        # Validate inputs
        if delta_time <= 0:
            raise ValueError("delta_time must be positive")
        if not isinstance(input, PlayerInput):
            raise TypeError("input must be PlayerInput")
        if not isinstance(collision, CollisionInfo):
            raise TypeError("collision must be CollisionInfo")

        # Horizontal movement
        direction = 0
        if input.left:
            direction -= 1
        if input.right:
            direction += 1

        if direction != 0:
            self.vx = accelerate(self.vx, direction, delta_time, self.config)
        else:
            self.vx = apply_friction(self.vx, delta_time, self.config)

        # Vertical movement
        self.vy = apply_gravity(self.vy, delta_time, self.config)

        # Update coyote timer
        if collision.on_ground:
            self._coyote_timer = self.config.coyote_time
            self._jumps_used = 0
        else:
            if self._coyote_timer > 0:
                self._coyote_timer -= delta_time
                if self._coyote_timer < 0:
                    self._coyote_timer = 0

        # Wall detection
        self._wall_dir = 0
        if collision.on_wall_left:
            self._wall_dir = -1
        elif collision.on_wall_right:
            self._wall_dir = 1

        # Jump handling
        if input.jump_pressed:
            self._handle_jump(collision)

        # Apply wall slide
        if self._wall_dir != 0 and not collision.on_ground and self.vy > 0:
            self.vy = min(self.vy, self.config.wall_slide_speed)

        # Update position
        self.x += self.vx * delta_time
        self.y += self.vy * delta_time

        # Update animation state
        self._update_state(collision)

        self._was_on_ground = collision.on_ground

    def _handle_jump(self, collision: CollisionInfo) -> None:
        """Process jump input with coyote time and double jump."""
        # Ground jump (with coyote time)
        if self._coyote_timer > 0:
            self.vy = self.config.jump_velocity
            self._jumps_used = 1
            self._coyote_timer = 0
            return

        # Wall jump
        if self._wall_dir != 0:
            self.vx = -self._wall_dir * self.config.wall_jump_velocity_x
            self.vy = self.config.wall_jump_velocity_y
            self._jumps_used = 1
            return

        # Double jump (only if not already used)
        if self._jumps_used < 2:
            self.vy = self.config.double_jump_velocity
            self._jumps_used += 1

    def _update_state(self, collision: CollisionInfo) -> None:
        """Determine animation state based on current conditions."""
        if collision.on_ground:
            if abs(self.vx) > 10:
                self.state = PlayerState.RUN
            else:
                self.state = PlayerState.IDLE
        else:
            if self._wall_dir != 0 and self.vy > 0:
                self.state = PlayerState.WALL_SLIDE
            elif self.vy < 0:
                self.state = PlayerState.JUMP if self._jumps_used <= 1 else PlayerState.DOUBLE_JUMP
            else:
                self.state = PlayerState.FALL

    def get_animation_name(self) -> str:
        """Return the animation name for the current state."""
        return self.state.name.lower()

    def reset(self, x: float = 0.0, y: float = 0.0) -> None:
        """Reset player to initial position and state."""
        self.x = x
        self.y = y
        self.vx = 0.0
        self.vy = 0.0
        self.state = PlayerState.IDLE
        self._jumps_used = 0
        self._coyote_timer = 0.0
        self._was_on_ground = False
        self._wall_dir = 0
"""
Player Controller for Roguelike Dungeon v2.

Handles player movement, input, animation state machine, and camera follow.
Designed to be framework-agnostic; works with any game engine that provides
a sprite with position, velocity, and a method to change animations.
"""

from __future__ import annotations

from typing import Optional, Dict, Callable, Any

class InputState:
    """Represents the current state of player input."""
    def __init__(self) -> None:
        self.left = False
        self.right = False
        self.up = False
        self.down = False
        self.jump_pressed = False
        self.attack_pressed = False
        self.dash_pressed = False

    def reset(self) -> None:
        """Clear all input flags."""
        self.left = False
        self.right = False
        self.up = False
        self.down = False
        self.jump_pressed = False
        self.attack_pressed = False
        self.dash_pressed = False


class PlayerController:
    """
    Manages player movement, animation state, and camera follow.

    Attributes:
        player: The player sprite object (must have position, velocity, and set_animation).
        input_state: Current input state.
        speed: Base movement speed (pixels per second).
        acceleration: Rate of acceleration.
        friction: Deceleration when no input.
        max_speed: Maximum speed.
        jump_velocity: Initial jump velocity.
        gravity: Gravity applied when in air.
        camera: Optional camera object to follow the player.
        state: Current animation state (e.g., 'idle', 'walk', 'jump').
    """

    def __init__(
        self,
        player: Any,
        input_state: Optional[InputState] = None,
        speed: float = 200.0,
        acceleration: float = 800.0,
        friction: float = 600.0,
        max_speed: float = 300.0,
        jump_velocity: float = -400.0,
        gravity: float = 800.0,
        camera: Optional[Any] = None,
    ) -> None:
        """
        Initialize the controller.

        Args:
            player: The player sprite object. Must have:
                - position (x, y) as attributes or properties.
                - velocity (vx, vy) as attributes or properties.
                - set_animation(name: str) method to change animation.
            input_state: Input state object; if None, a new one is created.
            speed: Base movement speed.
            acceleration: Acceleration rate.
            friction: Deceleration when no input.
            max_speed: Maximum horizontal speed.
            jump_velocity: Initial upward velocity for jump.
            gravity: Gravity acceleration applied when in air.
            camera: Optional camera object with a `center_on(x, y)` method.
        """
        self.player = player
        self.input_state = input_state if input_state else InputState()
        self.speed = speed
        self.acceleration = acceleration
        self.friction = friction
        self.max_speed = max_speed
        self.jump_velocity = jump_velocity
        self.gravity = gravity
        self.camera = camera
        self.state = 'idle'
        self._on_ground = True
        self._jump_buffer = 0.0
        self._jump_buffer_time = 0.1  # seconds
        self._coyote_time = 0.1
        self._coyote_timer = 0.0

    def update(self, delta_time: float) -> None:
        """
        Update player movement, animation, and camera.

        Args:
            delta_time: Time since last update in seconds.
        """
        if delta_time <= 0:
            return

        self._handle_movement(delta_time)
        self._update_animation()
        self._update_camera()

    def _handle_movement(self, dt: float) -> None:
        """Apply input, acceleration, gravity, and jump logic."""
        # Horizontal movement
        target_velocity = 0.0
        if self.input_state.left:
            target_velocity -= self.speed
        if self.input_state.right:
            target_velocity += self.speed

        # Accelerate or decelerate
        if target_velocity != 0:
            # Accelerate toward target
            self.player.vx = self._approach(
                self.player.vx, target_velocity, self.acceleration * dt
            )
        else:
            # Apply friction
            self.player.vx = self._approach(self.player.vx, 0, self.friction * dt)

        # Clamp to max speed
        self.player.vx = max(-self.max_speed, min(self.max_speed, self.player.vx))

        # Vertical movement (gravity)
        if not self._on_ground:
            self.player.vy += self.gravity * dt

        # Jump handling
        self._handle_jump(dt)

        # Update position
        self.player.x += self.player.vx * dt
        self.player.y += self.player.vy * dt

        # Ground check (simplified; real game would use collision)
        if self.player.y >= 0:  # Example ground level
            self.player.y = 0
            self.player.vy = 0
            self._on_ground = True
            self._coyote_timer = self._coyote_time
        else:
            self._on_ground = False
            if self._coyote_timer > 0:
                self._coyote_timer -= dt

    def _handle_jump(self, dt: float) -> None:
        """Process jump input with buffering and coyote time."""
        if self.input_state.jump_pressed:
            self._jump_buffer = self._jump_buffer_time
        else:
            if self._jump_buffer > 0:
                self._jump_buffer -= dt

        can_jump = (self._on_ground or self._coyote_timer > 0) and self._jump_buffer > 0
        if can_jump:
            self.player.vy = self.jump_velocity
            self._on_ground = False
            self._jump_buffer = 0
            self._coyote_timer = 0

        # Reset jump press after handling
        self.input_state.jump_pressed = False

    def _update_animation(self) -> None:
        """Determine and set the appropriate animation based on player state."""
        # Determine horizontal direction for animation
        if self.player.vx > 10:
            self.player.facing = 'right'
        elif self.player.vx < -10:
            self.player.facing = 'left'

        # State machine
        if not self._on_ground:
            if self.player.vy < 0:
                new_state = 'jump'
            else:
                new_state = 'fall'
        else:
            if abs(self.player.vx) > 10:
                new_state = 'walk'
            elif self.input_state.attack_pressed:
                new_state = 'attack'
            elif self.input_state.dash_pressed:
                new_state = 'dash'
            else:
                new_state = 'idle'

        if new_state != self.state:
            self.state = new_state
            self.player.set_animation(new_state)

        # Reset transient input flags
        self.input_state.attack_pressed = False
        self.input_state.dash_pressed = False

    def _update_camera(self) -> None:
        """Make the camera follow the player if a camera is set."""
        if self.camera is not None:
            self.camera.center_on(self.player.x, self.player.y)

    @staticmethod
    def _approach(current: float, target: float, delta: float) -> float:
        """Move current toward target by at most delta."""
        if current < target:
            return min(current + delta, target)
        elif current > target:
            return max(current - delta, target)
        return current

    def set_input_state(self, input_state: InputState) -> None:
        """Replace the input state object."""
        self.input_state = input_state

    def get_state(self) -> str:
        """Return the current animation state."""
        return self.state

    def is_on_ground(self) -> bool:
        """Return whether the player is on the ground."""
        return self._on_ground


# Example usage (commented out):
# if __name__ == "__main__":
#     class Player:
#         def __init__(self):
#             self.x = 0
#             self.y = 0
#             self.vx = 0
#             self.vy = 0
#             self.facing = 'right'
#         def set_animation(self, name):
#             print(f"Animation: {name}")
#
#     class Camera:
#         def center_on(self, x, y):
#             print(f"Camera centered on ({x}, {y})")
#
#     player = Player()
#     cam = Camera()
#     controller = PlayerController(player, camera=cam)
#     input_state = InputState()
#     input_state.right = True
#     input_state.jump_pressed = True
#     controller.set_input_state(input_state)
#     controller.update(0.016)  # 60 FPS
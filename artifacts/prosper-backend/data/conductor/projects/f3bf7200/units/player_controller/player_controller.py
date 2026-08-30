"""
Player Controller for a 2D platformer.
Implements run, jump, double-jump, wall-slide, coyote time,
and an animation state machine.

Usage:
    controller = PlayerController(gravity=1200, move_speed=300, jump_velocity=-600, max_fall_speed=800)
    # In game loop:
    controller.update(dt, input_dict)
    # input_dict: {'left': bool, 'right': bool, 'jump': bool, 'jump_pressed': bool}
    # Use controller.x, controller.y, controller.velocity_x, controller.velocity_y
"""

class PlayerController:
    """Handles player physics and animation state transitions."""

    # Animation state names
    ANIM_IDLE = "idle"
    ANIM_RUN = "run"
    ANIM_JUMP = "jump"
    ANIM_FALL = "fall"
    ANIM_WALL_SLIDE = "wall_slide"

    def __init__(self, gravity=1200.0, move_speed=300.0, jump_velocity=-600.0,
                 max_fall_speed=800.0, wall_slide_max_speed=150.0,
                 coyote_time=0.1, jump_buffer_time=0.1,
                 double_jump_enabled=True):
        """
        Initialize the controller.

        Args:
            gravity (float): Vertical acceleration (px/s^2).
            move_speed (float): Horizontal speed (px/s).
            jump_velocity (float): Initial vertical velocity on jump (negative = up).
            max_fall_speed (float): Terminal fall speed (px/s).
            wall_slide_max_speed (float): Max vertical speed while sliding on wall.
            coyote_time (float): Seconds after leaving ground to still allow jump.
            jump_buffer_time (float): Seconds to buffer a jump press before landing.
            double_jump_enabled (bool): Whether double jump is allowed.
        """
        self.gravity = gravity
        self.move_speed = move_speed
        self.jump_velocity = jump_velocity
        self.max_fall_speed = max_fall_speed
        self.wall_slide_max_speed = wall_slide_max_speed
        self.coyote_time = coyote_time
        self.jump_buffer_time = jump_buffer_time
        self.double_jump_enabled = double_jump_enabled

        # Position / velocity
        self.x = 0.0
        self.y = 0.0
        self.velocity_x = 0.0
        self.velocity_y = 0.0

        # Ground / wall detection (set externally by collision system)
        self.is_on_ground = False
        self.is_on_wall = False
        self.wall_normal = 0  # -1 for left wall, 1 for right wall

        # Internal timers
        self._coyote_timer = 0.0
        self._jump_buffer_timer = 0.0
        self._jumps_used = 0  # number of jumps already performed (for double jump)

        # Animation state
        self.current_animation = self.ANIM_IDLE

        # Input state (last update)
        self._input = {
            "left": False,
            "right": False,
            "jump": False,
            "jump_pressed": False
        }

    def reset(self, x=0.0, y=0.0):
        """Reset the player to a position and clear state."""
        self.x = x
        self.y = y
        self.velocity_x = 0.0
        self.velocity_y = 0.0
        self.is_on_ground = False
        self.is_on_wall = False
        self.wall_normal = 0
        self._coyote_timer = 0.0
        self._jump_buffer_timer = 0.0
        self._jumps_used = 0
        self.current_animation = self.ANIM_IDLE

    def update(self, dt, input_dict):
        """
        Update the controller state.

        Args:
            dt (float): Delta time in seconds.
            input_dict (dict): Input flags:
                'left' (bool), 'right' (bool), 'jump' (bool), 'jump_pressed' (bool)
        """
        if dt <= 0:
            return

        # Validate input keys (defensive)
        self._input["left"] = bool(input_dict.get("left", False))
        self._input["right"] = bool(input_dict.get("right", False))
        self._input["jump"] = bool(input_dict.get("jump", False))
        self._input["jump_pressed"] = bool(input_dict.get("jump_pressed", False))

        # Update timers
        self._coyote_timer = max(0.0, self._coyote_timer - dt)
        self._jump_buffer_timer = max(0.0, self._jump_buffer_timer - dt)

        # If on ground, reset jump count and coyote timer
        if self.is_on_ground:
            self._jumps_used = 0
            self._coyote_timer = self.coyote_time

        # Buffer jump press
        if self._input["jump_pressed"]:
            self._jump_buffer_timer = self.jump_buffer_time

        # Horizontal movement
        move_direction = 0
        if self._input["left"]:
            move_direction -= 1
        if self._input["right"]:
            move_direction += 1

        # Apply horizontal velocity
        self.velocity_x = move_direction * self.move_speed

        # Jump logic
        if self._jump_buffer_timer > 0:
            # Check if we can jump (ground, coyote, or double jump)
            can_ground_jump = self.is_on_ground or self._coyote_timer > 0
            can_double_jump = self.double_jump_enabled and self._jumps_used < 2 and not self.is_on_ground

            if can_ground_jump or can_double_jump:
                self.velocity_y = self.jump_velocity
                self._jumps_used += 1
                self._jump_buffer_timer = 0.0
                self._coyote_timer = 0.0

        # Wall slide detection (if on wall and not on ground)
        if self.is_on_wall and not self.is_on_ground:
            # Limit fall speed while sliding
            if self.velocity_y > self.wall_slide_max_speed:
                self.velocity_y = self.wall_slide_max_speed

        # Apply gravity if not on ground
        if not self.is_on_ground:
            self.velocity_y += self.gravity * dt
            if self.velocity_y > self.max_fall_speed:
                self.velocity_y = self.max_fall_speed

        # Update position
        self.x += self.velocity_x * dt
        self.y += self.velocity_y * dt

        # Determine animation state
        self._update_animation()

    def _update_animation(self):
        """Set the current animation based on movement state."""
        if self.is_on_ground:
            if abs(self.velocity_x) > 10:
                self.current_animation = self.ANIM_RUN
            else:
                self.current_animation = self.ANIM_IDLE
        else:
            if self.is_on_wall and self.velocity_y > 0 and self.wall_normal != 0:
                self.current_animation = self.ANIM_WALL_SLIDE
            elif self.velocity_y < 0:
                self.current_animation = self.ANIM_JUMP
            else:
                self.current_animation = self.ANIM_FALL

    # Convenience properties
    @property
    def is_jumping(self):
        """True if the player is in the air moving upward."""
        return not self.is_on_ground and self.velocity_y < 0

    @property
    def is_falling(self):
        """True if the player is in the air moving downward."""
        return not self.is_on_ground and self.velocity_y > 0

    @property
    def is_sliding(self):
        """True if the player is wall-sliding."""
        return self.is_on_wall and not self.is_on_ground and self.velocity_y > 0

# ===== Usage Example =====
if __name__ == "__main__":
    # Create controller
    player = PlayerController()

    # Simulate a simple game loop
    import time
    start = time.time()
    dt = 1/60.0
    for i in range(120):  # 2 seconds
        input_state = {
            "left": False,
            "right": True,
            "jump": False,
            "jump_pressed": (i == 30)  # press jump at frame 30
        }
        player.update(dt, input_state)
        # In real game, you'd set player.is_on_ground, etc. from collision
        if i == 60:
            player.is_on_ground = True  # simulate landing
        if i % 30 == 0:
            print(f"Frame {i}: x={player.x:.1f}, y={player.y:.1f}, anim={player.current_animation}")
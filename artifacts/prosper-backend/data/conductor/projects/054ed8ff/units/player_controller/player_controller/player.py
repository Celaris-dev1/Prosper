from enum import Enum
from .constants import (
    GRAVITY,
    MOVE_SPEED,
    JUMP_VELOCITY,
    DOUBLE_JUMP_VELOCITY,
    WALL_SLIDE_MAX_FALL_SPEED,
    COYOTE_TIME,
    MAX_JUMPS,
    TERMINAL_VELOCITY,
)

class PlayerState(Enum):
    IDLE = "idle"
    RUN = "run"
    JUMP = "jump"
    DOUBLE_JUMP = "double_jump"
    FALL = "fall"
    WALL_SLIDE = "wall_slide"

class Player:
    def __init__(self, x=0.0, y=0.0):
        self.x = x
        self.y = y
        self.vx = 0.0
        self.vy = 0.0
        self.on_ground = False
        self.wall_slide = False
        self.jumps_left = MAX_JUMPS
        self.coyote_timer = 0.0
        self.state = PlayerState.IDLE
        self.facing = 1  # 1 = right, -1 = left

    def update(self, dt, input):
        """
        Update player physics and state.
        dt: time step in seconds.
        input: dict with keys:
            left (bool), right (bool),
            jump_pressed (bool), jump_held (bool)
        """
        # Validate input keys (defensive)
        left = bool(input.get("left", False))
        right = bool(input.get("right", False))
        jump_pressed = bool(input.get("jump_pressed", False))
        jump_held = bool(input.get("jump_held", False))

        # Horizontal movement
        if left and not right:
            self.vx = -MOVE_SPEED
            self.facing = -1
        elif right and not left:
            self.vx = MOVE_SPEED
            self.facing = 1
        else:
            self.vx = 0.0

        # Apply gravity
        self.vy += GRAVITY * dt
        if self.vy > TERMINAL_VELOCITY:
            self.vy = TERMINAL_VELOCITY

        # Integrate position
        self.x += self.vx * dt
        self.y += self.vy * dt

        # Coyote time
        if self.on_ground:
            self.coyote_timer = COYOTE_TIME
        else:
            self.coyote_timer -= dt
            if self.coyote_timer < 0:
                self.coyote_timer = 0.0

        # Jump handling
        if jump_pressed:
            if self.on_ground or self.coyote_timer > 0:
                self.vy = JUMP_VELOCITY
                self.on_ground = False
                self.coyote_timer = 0.0
                self.jumps_left = MAX_JUMPS - 1
            elif self.jumps_left > 0:
                self.vy = DOUBLE_JUMP_VELOCITY
                self.jumps_left -= 1
                self.state = PlayerState.DOUBLE_JUMP

        # Wall slide (flag set externally by collision detection)
        if not self.on_ground and self.wall_slide:
            if self.vy > WALL_SLIDE_MAX_FALL_SPEED:
                self.vy = WALL_SLIDE_MAX_FALL_SPEED
            self.state = PlayerState.WALL_SLIDE
        else:
            # Determine state based on movement
            if self.on_ground:
                if abs(self.vx) > 0:
                    self.state = PlayerState.RUN
                else:
                    self.state = PlayerState.IDLE
            else:
                if self.vy < 0:
                    if self.state != PlayerState.DOUBLE_JUMP:
                        self.state = PlayerState.JUMP
                else:
                    self.state = PlayerState.FALL

        # Reset jumps when landing
        if self.on_ground:
            self.jumps_left = MAX_JUMPS

    def set_on_ground(self, value):
        self.on_ground = value
        if value:
            self.jumps_left = MAX_JUMPS

    def set_wall_slide(self, value):
        self.wall_slide = value
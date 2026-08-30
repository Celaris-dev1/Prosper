"""
Player Controller for Phaser-style platformer movement.
Implements run, jump, double-jump, wall-slide, coyote time, and animation FSM.
"""

from typing import Dict, Optional, List, Union


class PlayerController:
    """
    Handles player physics and state transitions for a 2D platformer.
    The controller expects external systems to provide collision info
    (grounded, wall contacts) and input via the update method.
    """

    def __init__(self, config: Optional[Dict[str, float]] = None):
        """
        Initialize the controller with default or custom configuration.

        Args:
            config: Optional dictionary overriding default physics parameters.
        """
        self.config = {
            'gravity': 2000.0,          # px/s^2
            'max_speed': 300.0,         # px/s
            'acceleration': 2000.0,     # px/s^2
            'friction': 0.8,            # per frame (60fps)
            'jump_velocity': -600.0,    # px/s (negative = up)
            'double_jump_velocity': -500.0,
            'wall_slide_speed': 150.0,  # max fall speed while wall-sliding
            'coyote_time': 0.1,         # seconds
            'jump_buffer': 0.1,         # seconds
            'max_jumps': 2,             # includes initial jump
        }
        if config:
            self.config.update(config)

        # Position and velocity
        self.position: List[float] = [0.0, 0.0]
        self.velocity: List[float] = [0.0, 0.0]

        # Collision state (set externally)
        self.on_ground: bool = False
        self.on_wall_left: bool = False
        self.on_wall_right: bool = False

        # Timers
        self.coyote_time_remaining: float = 0.0
        self.jump_buffer_remaining: float = 0.0

        # Jump counters
        self.jumps_remaining: int = self.config['max_jumps']

        # Movement state (physics)
        self.state: str = 'idle'
        # Animation state (derived from movement state)
        self.animation_state: str = 'idle'
        # Facing direction: 1 = right, -1 = left
        self.facing: int = 1

    def set_grounded(self, grounded: bool) -> None:
        """
        Update grounded status from collision system.

        Args:
            grounded: True if the player is on solid ground.
        """
        if grounded and not self.on_ground:
            # Landed: reset jumps and clear coyote time
            self.jumps_remaining = self.config['max_jumps']
            self.coyote_time_remaining = 0.0
        self.on_ground = grounded

    def set_wall(self, left: bool, right: bool) -> None:
        """
        Update wall contact status from collision system.

        Args:
            left: True if touching a wall on the left.
            right: True if touching a wall on the right.
        """
        self.on_wall_left = left
        self.on_wall_right = right

    def update(self, dt: float, input: Dict[str, Union[bool, float]]) -> None:
        """
        Advance the simulation by dt seconds.

        Args:
            dt: Time step in seconds.
            input: Dictionary with keys:
                - 'left' (bool): move left
                - 'right' (bool): move right
                - 'jump_pressed' (bool): jump button just pressed
                - 'jump_held' (bool): jump button held (optional, not used)
        """
        # Validate input
        if not isinstance(input, dict):
            raise TypeError("input must be a dictionary")
        for key in ('left', 'right', 'jump_pressed'):
            if key not in input:
                raise ValueError(f"Missing required input key: {key}")
            if not isinstance(input[key], bool):
                raise TypeError(f"Input key '{key}' must be boolean")

        # Jump buffer
        if input['jump_pressed']:
            self.jump_buffer_remaining = self.config['jump_buffer']
        else:
            self.jump_buffer_remaining = max(0.0, self.jump_buffer_remaining - dt)

        # Coyote time
        if self.on_ground:
            self.coyote_time_remaining = self.config['coyote_time']
        else:
            self.coyote_time_remaining = max(0.0, self.coyote_time_remaining - dt)

        # Horizontal movement
        direction = 0
        if input['left']:
            direction -= 1
        if input['right']:
            direction += 1

        if direction != 0:
            self.facing = direction
            self.velocity[0] += direction * self.config['acceleration'] * dt
            # Clamp to max speed
            self.velocity[0] = max(
                -self.config['max_speed'],
                min(self.config['max_speed'], self.velocity[0])
            )
        else:
            # Apply friction (frame-rate independent)
            friction_factor = self.config['friction'] ** (dt * 60.0)
            self.velocity[0] *= friction_factor
            if abs(self.velocity[0]) < 1.0:
                self.velocity[0] = 0.0

        # Gravity
        self.velocity[1] += self.config['gravity'] * dt

        # Wall slide
        if (self.on_wall_left or self.on_wall_right) and not self.on_ground and self.velocity[1] > 0:
            self.velocity[1] = min(self.velocity[1], self.config['wall_slide_speed'])
            self.state = 'wall_slide'
        else:
            # Determine state based on vertical velocity and ground
            if self.on_ground:
                if abs(self.velocity[0]) > 10.0:
                    self.state = 'run'
                else:
                    self.state = 'idle'
            else:
                if self.velocity[1] < 0:
                    self.state = 'jump'
                else:
                    self.state = 'fall'

        # Jump handling
        if self.jump_buffer_remaining > 0:
            # Can jump if on ground, coyote time, or double jump available
            if self.on_ground or self.coyote_time_remaining > 0:
                self.velocity[1] = self.config['jump_velocity']
                self.jumps_remaining -= 1
                self.jump_buffer_remaining = 0.0
                self.coyote_time_remaining = 0.0
                self.state = 'jump'
            elif self.jumps_remaining > 0:
                # Double jump
                self.velocity[1] = self.config['double_jump_velocity']
                self.jumps_remaining -= 1
                self.jump_buffer_remaining = 0.0
                self.state = 'double_jump'

        # Update position
        self.position[0] += self.velocity[0] * dt
        self.position[1] += self.velocity[1] * dt

        # Update animation state
        self._update_animation()

    def _update_animation(self) -> None:
        """Map movement state to animation state."""
        if self.state == 'idle':
            self.animation_state = 'idle'
        elif self.state == 'run':
            self.animation_state = 'run'
        elif self.state == 'jump':
            self.animation_state = 'jump'
        elif self.state == 'double_jump':
            self.animation_state = 'double_jump'
        elif self.state == 'wall_slide':
            self.animation_state = 'wall_slide'
        elif self.state == 'fall':
            self.animation_state = 'fall'
        else:
            self.animation_state = 'idle'

    def reset(self, x: float = 0.0, y: float = 0.0) -> None:
        """Reset the controller to initial state."""
        self.position = [x, y]
        self.velocity = [0.0, 0.0]
        self.on_ground = False
        self.on_wall_left = False
        self.on_wall_right = False
        self.coyote_time_remaining = 0.0
        self.jump_buffer_remaining = 0.0
        self.jumps_remaining = self.config['max_jumps']
        self.state = 'idle'
        self.animation_state = 'idle'
        self.facing = 1
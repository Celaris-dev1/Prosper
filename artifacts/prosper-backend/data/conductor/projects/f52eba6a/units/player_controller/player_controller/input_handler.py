"""
Input handler for the Storm Riders player controller.
Maps raw input events to logical actions (move, shoot, slam, etc.).
Designed to be framework-agnostic; can be fed with any input source.
"""

from typing import Dict, Any, Optional, Tuple
from enum import Enum


class InputAction(Enum):
    """Logical actions the player can perform."""
    MOVE_LEFT = "move_left"
    MOVE_RIGHT = "move_right"
    MOVE_UP = "move_up"
    MOVE_DOWN = "move_down"
    SHOOT = "shoot"
    SLAM = "slam"
    DASH = "dash"


class InputHandler:
    """
    Processes raw input events and produces a normalized action state.
    Supports both digital (key/button) and analog (joystick) input.
    """

    def __init__(self, deadzone: float = 0.2):
        self.deadzone = deadzone
        self._digital_state: Dict[InputAction, bool] = {action: False for action in InputAction}
        self._analog_vector: Tuple[float, float] = (0.0, 0.0)
        self._shoot_pressed = False
        self._slam_pressed = False
        self._dash_pressed = False

    def set_digital(self, action: InputAction, pressed: bool) -> None:
        """Set the state of a digital input (key/button)."""
        if not isinstance(action, InputAction):
            raise ValueError(f"Invalid action: {action}")
        self._digital_state[action] = bool(pressed)

    def set_analog_vector(self, x: float, y: float) -> None:
        """Set the analog input vector (e.g., from a joystick)."""
        # Apply deadzone
        magnitude = (x * x + y * y) ** 0.5
        if magnitude < self.deadzone:
            self._analog_vector = (0.0, 0.0)
        else:
            # Normalize to max magnitude 1.0
            scale = min(1.0, magnitude)
            self._analog_vector = (x * scale / magnitude, y * scale / magnitude)

    def press_action(self, action: InputAction) -> None:
        """Simulate a one-shot press (for edge detection)."""
        if action == InputAction.SHOOT:
            self._shoot_pressed = True
        elif action == InputAction.SLAM:
            self._slam_pressed = True
        elif action == InputAction.DASH:
            self._dash_pressed = True
        else:
            self.set_digital(action, True)

    def release_action(self, action: InputAction) -> None:
        """Simulate a release."""
        if action == InputAction.SHOOT:
            self._shoot_pressed = False
        elif action == InputAction.SLAM:
            self._slam_pressed = False
        elif action == InputAction.DASH:
            self._dash_pressed = False
        else:
            self.set_digital(action, False)

    def get_move_vector(self) -> Tuple[float, float]:
        """
        Returns the combined movement vector from digital and analog inputs.
        Digital inputs are treated as unit vectors; analog overrides if present.
        """
        # Start with analog
        move_x, move_y = self._analog_vector

        # Add digital contributions
        if self._digital_state[InputAction.MOVE_LEFT]:
            move_x -= 1.0
        if self._digital_state[InputAction.MOVE_RIGHT]:
            move_x += 1.0
        if self._digital_state[InputAction.MOVE_UP]:
            move_y -= 1.0
        if self._digital_state[InputAction.MOVE_DOWN]:
            move_y += 1.0

        # Clamp to unit circle
        magnitude = (move_x * move_x + move_y * move_y) ** 0.5
        if magnitude > 1.0:
            move_x /= magnitude
            move_y /= magnitude

        return (move_x, move_y)

    def is_shoot_pressed(self) -> bool:
        """True if shoot is currently held down."""
        return self._digital_state[InputAction.SHOOT] or self._shoot_pressed

    def is_slam_pressed(self) -> bool:
        """True if slam is currently held down."""
        return self._digital_state[InputAction.SLAM] or self._slam_pressed

    def is_dash_pressed(self) -> bool:
        """True if dash is currently held down."""
        return self._digital_state[InputAction.DASH] or self._dash_pressed

    def consume_shoot_edge(self) -> bool:
        """Returns True if shoot was pressed this frame and clears the edge flag."""
        edge = self._shoot_pressed
        self._shoot_pressed = False
        return edge

    def consume_slam_edge(self) -> bool:
        """Returns True if slam was pressed this frame and clears the edge flag."""
        edge = self._slam_pressed
        self._slam_pressed = False
        return edge

    def consume_dash_edge(self) -> bool:
        """Returns True if dash was pressed this frame and clears the edge flag."""
        edge = self._dash_pressed
        self._dash_pressed = False
        return edge

    def reset(self) -> None:
        """Clear all input state."""
        self._digital_state = {action: False for action in InputAction}
        self._analog_vector = (0.0, 0.0)
        self._shoot_pressed = False
        self._slam_pressed = False
        self._dash_pressed = False
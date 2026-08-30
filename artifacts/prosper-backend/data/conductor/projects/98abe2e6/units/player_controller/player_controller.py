"""
Player Controller Service for a Phaser-style space shooter.

This module provides a `PlayerController` class that handles player movement,
input handling, animation state machine, and camera follow logic. It is
designed to be integrated into a game loop (e.g., Phaser's update method) and
is framework-agnostic, expecting input events to be passed as simple objects.

Security considerations:
- All input is validated and sanitized to prevent injection or invalid states.
- No sensitive data is stored or transmitted.
"""

from typing import Dict, Optional, Tuple, Any
import math


class PlayerControllerError(Exception):
    """Base exception for player controller errors."""


class InvalidInputError(PlayerControllerError):
    """Raised when input data is malformed or out of bounds."""


class PlayerController:
    """
    Manages player state, movement, animation, and camera following.

    Attributes:
        x (float): Current x position.
        y (float): Current y position.
        vx (float): Horizontal velocity.
        vy (float): Vertical velocity.
        speed (float): Movement speed in pixels per second.
        state (str): Current animation state ('idle', 'moving', 'shooting').
        bounds (Dict[str, float]): World boundaries for clamping.
    """

    # Allowed states for the animation state machine
    VALID_STATES = {"idle", "moving", "shooting"}

    def __init__(
        self,
        initial_x: float = 0.0,
        initial_y: float = 0.0,
        speed: float = 300.0,
        bounds: Optional[Dict[str, float]] = None,
    ) -> None:
        """
        Initialize the player controller.

        Args:
            initial_x: Starting x position (default: 0).
            initial_y: Starting y position (default: 0).
            speed: Movement speed in pixels per second (default: 300).
            bounds: World boundaries as {'min_x', 'max_x', 'min_y', 'max_y'}.
                   If None, no clamping is applied.
        """
        self.x = self._validate_coordinate(initial_x, "initial_x")
        self.y = self._validate_coordinate(initial_y, "initial_y")
        self.speed = self._validate_speed(speed)
        self.vx = 0.0
        self.vy = 0.0
        self.state = "idle"
        self.bounds = self._validate_bounds(bounds)

        # Camera follow offset (e.g., centered on player)
        self.camera_offset_x = 0.0
        self.camera_offset_y = 0.0

    @staticmethod
    def _validate_coordinate(value: float, name: str) -> float:
        """Validate that a coordinate is a finite number."""
        if not isinstance(value, (int, float)) or not math.isfinite(value):
            raise InvalidInputError(f"{name} must be a finite number, got {value!r}")
        return float(value)

    @staticmethod
    def _validate_speed(speed: float) -> float:
        """Validate that speed is a positive finite number."""
        if not isinstance(speed, (int, float)) or not math.isfinite(speed) or speed < 0:
            raise InvalidInputError(f"speed must be a non-negative finite number, got {speed!r}")
        return float(speed)

    @staticmethod
    def _validate_bounds(bounds: Optional[Dict[str, float]]) -> Optional[Dict[str, float]]:
        """Validate bounds dictionary if provided."""
        if bounds is None:
            return None
        required_keys = {"min_x", "max_x", "min_y", "max_y"}
        if not isinstance(bounds, dict) or not required_keys.issubset(bounds.keys()):
            raise InvalidInputError(
                f"bounds must contain keys {required_keys}, got {bounds!r}"
            )
        for key in required_keys:
            value = bounds[key]
            if not isinstance(value, (int, float)) or not math.isfinite(value):
                raise InvalidInputError(f"bounds.{key} must be a finite number")
        # Ensure min < max
        if bounds["min_x"] >= bounds["max_x"] or bounds["min_y"] >= bounds["max_y"]:
            raise InvalidInputError("bounds min values must be less than max values")
        return {k: float(v) for k, v in bounds.items()}

    def handle_input(self, input_event: Dict[str, Any]) -> None:
        """
        Process a raw input event and update movement velocities.

        Expected input_event keys:
            - 'left' (bool): Move left.
            - 'right' (bool): Move right.
            - 'up' (bool): Move up.
            - 'down' (bool): Move down.
            - 'shoot' (bool): Shooting flag.

        All keys are optional; missing ones default to False.

        Args:
            input_event: Dictionary of input states.

        Raises:
            InvalidInputError: If input_event is not a dict or contains non-bool values.
        """
        if not isinstance(input_event, dict):
            raise InvalidInputError("input_event must be a dictionary")

        # Validate and extract booleans
        keys = ["left", "right", "up", "down", "shoot"]
        input_state = {}
        for key in keys:
            value = input_event.get(key, False)
            if not isinstance(value, bool):
                raise InvalidInputError(f"input_event[{key}] must be a boolean, got {value!r}")
            input_state[key] = value

        # Compute velocity based on input
        dx = 0.0
        dy = 0.0
        if input_state["left"]:
            dx -= 1.0
        if input_state["right"]:
            dx += 1.0
        if input_state["up"]:
            dy -= 1.0
        if input_state["down"]:
            dy += 1.0

        # Normalize diagonal movement
        if dx != 0.0 and dy != 0.0:
            inv_len = 1.0 / math.sqrt(2.0)
            dx *= inv_len
            dy *= inv_len

        self.vx = dx * self.speed
        self.vy = dy * self.speed

        # Update state based on movement and shooting
        if input_state["shoot"]:
            self.state = "shooting"
        elif dx != 0.0 or dy != 0.0:
            self.state = "moving"
        else:
            self.state = "idle"

    def update(self, delta_time: float) -> None:
        """
        Update player position based on velocity and delta time.

        Args:
            delta_time: Time elapsed since last update in seconds (must be > 0).

        Raises:
            InvalidInputError: If delta_time is not a positive finite number.
        """
        if not isinstance(delta_time, (int, float)) or not math.isfinite(delta_time) or delta_time <= 0:
            raise InvalidInputError(f"delta_time must be a positive finite number, got {delta_time!r}")

        self.x += self.vx * delta_time
        self.y += self.vy * delta_time

        # Clamp to bounds if provided
        if self.bounds is not None:
            self.x = min(max(self.x, self.bounds["min_x"]), self.bounds["max_x"])
            self.y = min(max(self.y, self.bounds["min_y"]), self.bounds["max_y"])

    def set_camera_offset(self, offset_x: float, offset_y: float) -> None:
        """
        Set the camera follow offset relative to player position.

        Args:
            offset_x: Horizontal offset.
            offset_y: Vertical offset.

        Raises:
            InvalidInputError: If offsets are not finite numbers.
        """
        self.camera_offset_x = self._validate_coordinate(offset_x, "offset_x")
        self.camera_offset_y = self._validate_coordinate(offset_y, "offset_y")

    def get_camera_position(self) -> Tuple[float, float]:
        """
        Return the camera's target position (player position + offset).

        Returns:
            Tuple of (camera_x, camera_y).
        """
        return (self.x + self.camera_offset_x, self.y + self.camera_offset_y)

    def get_state(self) -> str:
        """Return the current animation state."""
        return self.state

    def reset(self, x: Optional[float] = None, y: Optional[float] = None) -> None:
        """
        Reset player position and velocity to initial or specified values.

        Args:
            x: New x position (default: keep current).
            y: New y position (default: keep current).
        """
        if x is not None:
            self.x = self._validate_coordinate(x, "x")
        if y is not None:
            self.y = self._validate_coordinate(y, "y")
        self.vx = 0.0
        self.vy = 0.0
        self.state = "idle"


# =========================
# Usage example (commented)
# =========================
# if __name__ == "__main__":
#     # Create a player controller with bounds
#     controller = PlayerController(
#         initial_x=100,
#         initial_y=200,
#         speed=250,
#         bounds={"min_x": 0, "max_x": 800, "min_y": 0, "max_y": 600}
#     )
#
#     # Simulate input (e.g., from keyboard)
#     input_event = {"left": True, "right": False, "up": False, "down": False, "shoot": False}
#     controller.handle_input(input_event)
#
#     # Update with fixed delta time
#     controller.update(0.016)  # ~60 FPS
#
#     # Get camera position (centered on player)
#     cam_x, cam_y = controller.get_camera_position()
#     print(f"Player at ({controller.x}, {controller.y}), camera at ({cam_x}, {cam_y})")
#     print(f"State: {controller.get_state()}")
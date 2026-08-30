```python
"""
Player Controller for a web-based game server.

Handles player movement, input handling, animation state machine, and camera follow.
Designed to be used in a WebSocket or HTTP-based game server. All inputs are validated
to prevent malicious data injection. No external dependencies beyond the standard library.

Usage example:
    controller = PlayerController()
    controller.process_input({"type": "move", "direction": "left", "delta": 0.016})
    controller.update(0.016)
    state = controller.get_state()  # includes position, animation, camera offset
"""

from typing import Dict, Any, Optional, Tuple
import math


class InputValidationError(Exception):
    """Raised when input data is invalid or malformed."""
    pass


class PlayerController:
    """
    Manages player state, movement, animation, and camera following.

    The controller expects a dictionary input with keys:
        - type: "move", "jump", "stop", or "attack"
        - direction: "up", "down", "left", "right" (for move)
        - delta: time in seconds since last update (for move)
        - jump_power: optional, for jump
    All values are validated; invalid inputs raise InputValidationError.
    """

    # Movement speed in units per second
    BASE_SPEED = 250.0
    # Animation state machine transitions
    ANIMATION_TRANSITIONS = {
        "idle": {"move": "moving", "jump": "jumping"},
        "moving": {"stop": "idle", "jump": "jumping"},
        "jumping": {"land": "idle", "move": "moving"},
        "attacking": {"end": "idle"}
    }

    def __init__(self, start_x: float = 0.0, start_y: float = 0.0):
        """Initialize player at given position."""
        self.x = float(start_x)
        self.y = float(start_y)
        self.vx = 0.0
        self.vy = 0.0
        self.animation_state = "idle"
        self.camera_x = self.x
        self.camera_y = self.y
        self._is_on_ground = True
        self._jump_velocity = 0.0
        self._max_jump_height = 300.0
        self._gravity = 800.0
        self._speed = self.BASE_SPEED

    def process_input(self, data: Dict[str, Any]) -> None:
        """
        Process a single input event from the client.

        Args:
            data: Dictionary containing input event data.

        Raises:
            InputValidationError: If data is malformed or contains invalid values.
        """
        if not isinstance(data, dict):
            raise InputValidationError("Input data must be a dictionary")

        input_type = data.get("type")
        if not isinstance(input_type, str):
            raise InputValidationError("Missing or invalid 'type' field")

        if input_type == "move":
            self._handle_move(data)
        elif input_type == "jump":
            self._handle_jump(data)
        elif input_type == "stop":
            self._handle_stop()
        elif input_type == "attack":
            self._handle_attack()
        else:
            raise InputValidationError(f"Unknown input type: {input_type}")

    def _handle_move(self, data: Dict[str, Any]) -> None:
        """Handle movement input, validating direction and delta."""
        direction = data.get("direction")
        if direction not in ("up", "down", "left", "right"):
            raise InputValidationError("Invalid direction; must be one of: up, down, left, right")

        delta = data.get("delta")
        try:
            delta = float(delta)
        except (TypeError, ValueError):
            raise InputValidationError("delta must be a number")
        if delta < 0 or delta > 1.0:
            raise InputValidationError("delta must be between 0 and 1 seconds")

        # Calculate velocity based on direction
        if direction == "left":
            self.vx = -self._speed
        elif direction == "right":
            self.vx = self._speed
        elif direction == "up":
            self.vy = -self._speed
        elif direction == "down":
            self.vy = self._speed

        # Transition animation state
        self._set_animation_state("move")

    def _handle_jump(self, data: Dict[str, Any]) -> None:
        """Handle jump input; only works when on ground."""
        if not self._is_on_ground:
            return  # ignore if already in air

        jump_power = data.get("jump_power", 1.0)
        try:
            jump_power = float(jump_power)
        except (TypeError, ValueError):
            raise InputValidationError("jump_power must be a number")
        if jump_power <= 0 or jump_power > 2.0:
            raise InputValidationError("jump_power must be between 0 and 2")

        self._is_on_ground = False
        self._jump_velocity = math.sqrt(2 * self._gravity * self._max_jump_height) * jump_power
        self.vy = -self._jump_velocity
        self._set_animation_state("jump")

    def _handle_stop(self) -> None:
        """Stop horizontal/vertical movement."""
        self.vx = 0.0
        self.vy = 0.0
        self._set_animation_state("stop")

    def _handle_attack(self) -> None:
        """Trigger attack animation."""
        self._set_animation_state("attack")

    def _set_animation_state(self, trigger: str) -> None:
        """Transition animation state based on trigger."""
        transitions = self.ANIMATION_TRANSITIONS.get(self.animation_state, {})
        new_state = transitions.get(trigger)
        if new_state:
            self.animation_state = new_state

    def update(self, delta: float) -> None:
        """
        Update player position and physics.

        Args:
            delta: Time in seconds since last update.
        """
        if delta < 0 or delta > 1.0:
            raise ValueError("delta must be between 0 and 1 seconds")

        # Apply gravity if not on ground
        if not self._is_on_ground:
            self.vy += self._gravity * delta
            self.y += self.vy * delta
            # Simple ground collision (y >= 0)
            if self.y >= 0:
                self.y = 0
                self.vy = 0.0
                self._is_on_ground = True
                self._set_animation_state("land")
        else:
            # Horizontal movement
            self.x += self.vx * delta
            self.y += self.vy * delta

        # Clamp position to world bounds (e.g., 0..1000)
        self.x = max(0.0, min(self.x, 1000.0))
        self.y = max(0.0, min(self.y, 1000.0))

        # Update camera to follow player (smoothly in real game, here it's direct)
        self.camera_x = self.x
        self.camera_y = self.y

    def get_state(self) -> Dict[str, Any]:
        """Return current player state for sending to clients."""
        return {
            "x": self.x,
            "y": self.y,
            "vx": self.vx,
            "vy": self.vy,
            "animation_state": self.animation_state,
            "camera": {"x": self.camera_x, "y": self.camera_y},
            "on_ground": self._is_on_ground
        }

    def reset(self) -> None:
        """Reset player to initial state."""
        self.x = 0.0
        self.y = 0.0
        self.vx = 0.0
        self.vy = 0.0
        self.animation_state = "idle"
        self.camera_x = self.x
        self.camera_y = self.y
        self._is_on_ground = True
        self._jump_velocity = 0.0

# Usage example:
if __name__ == "__main__":
    controller = PlayerController()
    try:
        controller.process_input({"type": "move", "direction": "right", "delta": 0.016})
        controller.update(0.016)
        print(controller.get_state())
    except InputValidationError as e:
        print(f"Input error: {e}")
```
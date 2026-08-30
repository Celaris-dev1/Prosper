import math
import random
from typing import Dict, Any, Optional

# -----------------------------------------------------------------------------
# Simple 3D vector class (no external dependencies)
# -----------------------------------------------------------------------------
class Vector3:
    """Minimal 3D vector for position/velocity math."""
    __slots__ = ("x", "y", "z")

    def __init__(self, x: float = 0.0, y: float = 0.0, z: float = 0.0):
        self.x = float(x)
        self.y = float(y)
        self.z = float(z)

    def __add__(self, other: "Vector3") -> "Vector3":
        return Vector3(self.x + other.x, self.y + other.y, self.z + other.z)

    def __sub__(self, other: "Vector3") -> "Vector3":
        return Vector3(self.x - other.x, self.y - other.y, self.z - other.z)

    def __mul__(self, scalar: float) -> "Vector3":
        return Vector3(self.x * scalar, self.y * scalar, self.z * scalar)

    def __rmul__(self, scalar: float) -> "Vector3":
        return self.__mul__(scalar)

    def __truediv__(self, scalar: float) -> "Vector3":
        if scalar == 0:
            raise ValueError("Division by zero")
        return Vector3(self.x / scalar, self.y / scalar, self.z / scalar)

    def dot(self, other: "Vector3") -> float:
        return self.x * other.x + self.y * other.y + self.z * other.z

    def cross(self, other: "Vector3") -> "Vector3":
        return Vector3(
            self.y * other.z - self.z * other.y,
            self.z * other.x - self.x * other.z,
            self.x * other.y - self.y * other.x
        )

    def magnitude(self) -> float:
        return math.sqrt(self.x**2 + self.y**2 + self.z**2)

    def normalized(self) -> "Vector3":
        mag = self.magnitude()
        if mag == 0:
            return Vector3()
        return self / mag

    def __repr__(self) -> str:
        return f"Vector3({self.x:.2f}, {self.y:.2f}, {self.z:.2f})"


# -----------------------------------------------------------------------------
# Player Controller – handles ship movement, input, and physics
# -----------------------------------------------------------------------------
class PlayerController:
    """
    Simulates a spaceship's movement in 3D space.
    Input is provided as a dictionary with keys:
        - 'throttle' : 0.0 to 1.0 (forward thrust)
        - 'pitch'    : -1.0 to 1.0 (nose up/down)
        - 'yaw'      : -1.0 to 1.0 (turn left/right)
        - 'roll'     : -1.0 to 1.0 (rotate around forward axis)
    All values are clamped to valid ranges.
    """

    def __init__(
        self,
        position: Optional[Vector3] = None,
        velocity: Optional[Vector3] = None,
        pitch: float = 0.0,
        yaw: float = 0.0,
        roll: float = 0.0,
        max_speed: float = 100.0,
        acceleration: float = 50.0,
        drag: float = 0.1,
        rotation_speed: float = 1.0,   # radians per second
    ):
        self.position = position if position else Vector3()
        self.velocity = velocity if velocity else Vector3()
        self.pitch = pitch
        self.yaw = yaw
        self.roll = roll
        self.max_speed = max_speed
        self.acceleration = acceleration
        self.drag = drag
        self.rotation_speed = rotation_speed

    def _clamp_input(self, value: float, min_val: float, max_val: float) -> float:
        """Clamp a value to a range and ensure it's a float."""
        try:
            value = float(value)
        except (TypeError, ValueError):
            return 0.0
        return max(min_val, min(max_val, value))

    def apply_input(self, input_data: Dict[str, Any], dt: float) -> None:
        """
        Update the ship's state based on input and time delta.
        dt should be in seconds (positive).
        """
        if dt <= 0:
            raise ValueError("dt must be positive")

        # Validate and clamp inputs
        throttle = self._clamp_input(input_data.get("throttle", 0.0), 0.0, 1.0)
        pitch_input = self._clamp_input(input_data.get("pitch", 0.0), -1.0, 1.0)
        yaw_input = self._clamp_input(input_data.get("yaw", 0.0), -1.0, 1.0)
        roll_input = self._clamp_input(input_data.get("roll", 0.0), -1.0, 1.0)

        # Update orientation (simple Euler integration)
        self.pitch += pitch_input * self.rotation_speed * dt
        self.yaw += yaw_input * self.rotation_speed * dt
        self.roll += roll_input * self.rotation_speed * dt

        # Keep angles within reasonable bounds (avoid accumulation)
        self.pitch = self._wrap_angle(self.pitch)
        self.yaw = self._wrap_angle(self.yaw)
        self.roll = self._wrap_angle(self.roll)

        # Compute forward direction based on current orientation.
        # Using standard aerospace convention: pitch, yaw, roll (radians)
        forward = Vector3(
            math.cos(self.pitch) * math.cos(self.yaw),
            math.sin(self.pitch),
            math.cos(self.pitch) * math.sin(self.yaw)
        ).normalized()

        # Apply thrust
        if throttle > 0:
            thrust = forward * (self.acceleration * throttle * dt)
            self.velocity += thrust

        # Apply drag (simple linear damping)
        if self.velocity.magnitude() > 0:
            drag_force = self.velocity * (-self.drag * dt)
            self.velocity += drag_force

        # Clamp speed to max
        speed = self.velocity.magnitude()
        if speed > self.max_speed:
            self.velocity = self.velocity * (self.max_speed / speed)

        # Update position
        self.position += self.velocity * dt

    @staticmethod
    def _wrap_angle(angle: float) -> float:
        """Wrap angle to [-π, π]."""
        return (angle + math.pi) % (2 * math.pi) - math.pi

    def get_state(self) -> Dict[str, Any]:
        """Return a snapshot of the controller's state."""
        return {
            "position": {"x": self.position.x, "y": self.position.y, "z": self.position.z},
            "velocity": {"x": self.velocity.x, "y": self.velocity.y, "z": self.velocity.z},
            "orientation": {"pitch": self.pitch, "yaw": self.yaw, "roll": self.roll},
            "speed": self.velocity.magnitude(),
        }


# -----------------------------------------------------------------------------
# Camera – follows the player with smooth interpolation
# -----------------------------------------------------------------------------
class Camera:
    """
    Simple third-person camera that follows a PlayerController.
    Maintains a relative offset and uses lerp for smooth movement.
    """

    def __init__(self, target: PlayerController, offset: Vector3 = Vector3(0, 5, -10),
                 follow_speed: float = 5.0):
        self.target = target
        self.offset = offset
        self.follow_speed = follow_speed
        self.position = target.position + offset

    def update(self, dt: float) -> None:
        """Move camera toward target position + offset."""
        desired = self.target.position + self.offset
        # Linear interpolation
        alpha = 1.0 - math.exp(-self.follow_speed * dt)
        self.position = self.position + (desired - self.position) * alpha

    def get_position(self) -> Dict[str, float]:
        return {"x": self.position.x, "y": self.position.y, "z": self.position.z}


# -----------------------------------------------------------------------------
# Usage example (if run directly)
# -----------------------------------------------------------------------------
if __name__ == "__main__":
    # Create a player at origin
    player = PlayerController(max_speed=80.0, acceleration=40.0, drag=0.1)
    cam = Camera(player, offset=Vector3(0, 5, -10))

    # Simulate 2 seconds of forward thrust
    input_data = {"throttle": 1.0, "pitch": 0.0, "yaw": 0.0, "roll": 0.0}
    dt = 1.0 / 60.0  # 60 fps
    for _ in range(120):
        player.apply_input(input_data, dt)
        cam.update(dt)

    print("Player state:", player.get_state())
    print("Camera position:", cam.get_position())
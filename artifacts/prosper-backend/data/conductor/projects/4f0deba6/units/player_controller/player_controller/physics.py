"""Physics constants and helper functions for player movement."""
from dataclasses import dataclass

@dataclass(frozen=True)
class PhysicsConfig:
    """Tunable physics parameters."""
    gravity: float = 2000.0
    max_fall_speed: float = 800.0
    move_accel: float = 2000.0
    move_max_speed: float = 300.0
    friction: float = 0.85
    jump_velocity: float = -600.0
    double_jump_velocity: float = -500.0
    coyote_time: float = 0.1
    wall_slide_speed: float = 150.0
    wall_jump_velocity_x: float = 400.0
    wall_jump_velocity_y: float = -500.0

def apply_gravity(velocity_y: float, delta_time: float, config: PhysicsConfig) -> float:
    """Apply gravity to vertical velocity, clamped to max fall speed."""
    velocity_y += config.gravity * delta_time
    if velocity_y > config.max_fall_speed:
        velocity_y = config.max_fall_speed
    return velocity_y

def apply_friction(velocity_x: float, delta_time: float, config: PhysicsConfig) -> float:
    """Apply exponential friction when no horizontal input."""
    return velocity_x * (config.friction ** (delta_time * 60.0))

def accelerate(velocity_x: float, direction: int, delta_time: float, config: PhysicsConfig) -> float:
    """Accelerate toward max speed in given direction (-1, 0, 1)."""
    if direction == 0:
        return velocity_x
    target = direction * config.move_max_speed
    # Move toward target with acceleration
    if velocity_x < target:
        velocity_x = min(velocity_x + config.move_accel * delta_time, target)
    elif velocity_x > target:
        velocity_x = max(velocity_x - config.move_accel * delta_time, target)
    return velocity_x
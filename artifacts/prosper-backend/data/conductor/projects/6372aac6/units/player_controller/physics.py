import math

class ShipPhysics:
    """Handles ship movement physics: acceleration, friction, speed limits, rotation."""
    def __init__(self, mass=100.0, max_speed=50.0, acceleration=20.0, friction=0.1, turn_rate=2.0):
        self.mass = mass
        self.max_speed = max_speed
        self.acceleration = acceleration
        self.friction = friction
        self.turn_rate = turn_rate

    def apply_force(self, force, delta_time):
        """Convert a force vector to acceleration (F = ma)."""
        return (force[0] / self.mass, force[1] / self.mass)

    def update_velocity(self, velocity, acceleration, delta_time):
        """Integrate velocity with acceleration and apply friction + speed clamp."""
        new_vx = velocity[0] + acceleration[0] * delta_time
        new_vy = velocity[1] + acceleration[1] * delta_time
        # Apply friction (exponential decay)
        new_vx *= (1 - self.friction * delta_time)
        new_vy *= (1 - self.friction * delta_time)
        # Clamp to max speed
        speed = math.hypot(new_vx, new_vy)
        if speed > self.max_speed:
            scale = self.max_speed / speed
            new_vx *= scale
            new_vy *= scale
        return (new_vx, new_vy)

    def update_position(self, position, velocity, delta_time):
        """Integrate position from velocity."""
        return (position[0] + velocity[0] * delta_time,
                position[1] + velocity[1] * delta_time)

    def update_rotation(self, rotation, turn_input, delta_time):
        """Update rotation based on turn input (-1, 0, 1)."""
        return rotation + turn_input * self.turn_rate * delta_time
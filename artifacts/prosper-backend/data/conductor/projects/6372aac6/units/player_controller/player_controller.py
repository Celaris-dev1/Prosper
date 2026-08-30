from input_handler import InputHandler
from physics import ShipPhysics
from camera import Camera

class PlayerController:
    """Orchestrates input, physics, and camera for a player-controlled ship."""
    def __init__(self, initial_position=(0, 0), initial_rotation=0.0):
        self.position = initial_position
        self.rotation = initial_rotation
        self.velocity = (0.0, 0.0)
        self.input_handler = InputHandler()
        self.physics = ShipPhysics()
        self.camera = Camera(position=initial_position)

    def handle_input(self):
        """Convert raw input actions into a force vector and turn input."""
        actions = self.input_handler.get_actions()
        force_x = 0.0
        force_y = 0.0
        if actions['forward']:
            force_y += self.physics.acceleration
        if actions['backward']:
            force_y -= self.physics.acceleration
        if actions['left']:
            force_x -= self.physics.acceleration
        if actions['right']:
            force_x += self.physics.acceleration
        turn_input = 0
        if actions['turn_left']:
            turn_input -= 1
        if actions['turn_right']:
            turn_input += 1
        return (force_x, force_y), turn_input

    def update(self, delta_time):
        """Advance the simulation by one frame."""
        force, turn_input = self.handle_input()
        acceleration = self.physics.apply_force(force, delta_time)
        self.velocity = self.physics.update_velocity(self.velocity, acceleration, delta_time)
        self.position = self.physics.update_position(self.position, self.velocity, delta_time)
        self.rotation = self.physics.update_rotation(self.rotation, turn_input, delta_time)
        self.camera.follow(self.position, delta_time)

    def get_state(self):
        """Return a snapshot of the controller's state."""
        return {
            'position': self.position,
            'velocity': self.velocity,
            'rotation': self.rotation,
            'camera_position': self.camera.position,
            'camera_zoom': self.camera.zoom,
        }
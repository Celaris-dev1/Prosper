class Camera:
    """Smooth-follow camera that tracks a target position."""
    def __init__(self, position=(0, 0), zoom=1.0, follow_smoothing=0.1):
        self.position = position
        self.zoom = zoom
        self.follow_smoothing = follow_smoothing

    def follow(self, target_position, delta_time):
        """Move camera toward target with exponential smoothing."""
        dx = target_position[0] - self.position[0]
        dy = target_position[1] - self.position[1]
        self.position = (self.position[0] + dx * self.follow_smoothing * delta_time,
                         self.position[1] + dy * self.follow_smoothing * delta_time)
        return self.position
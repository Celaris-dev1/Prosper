class Physics:
    def __init__(self, gravity=9.8, flap_impulse=-5.0, max_fall_speed=10.0, min_y=0, max_y=800):
        self.gravity = gravity
        self.flap_impulse = flap_impulse
        self.max_fall_speed = max_fall_speed
        self.min_y = min_y
        self.max_y = max_y
        self.y = (min_y + max_y) / 2  # start in middle
        self.velocity = 0.0

    def update(self, dt):
        # Apply gravity
        self.velocity += self.gravity * dt
        # Clamp velocity to max fall speed
        if self.velocity > self.max_fall_speed:
            self.velocity = self.max_fall_speed
        # Update position
        self.y += self.velocity * dt
        # Clamp y position
        self.clamp_y()

    def flap(self):
        # Apply upward impulse
        self.velocity = self.flap_impulse

    def clamp_y(self):
        if self.y < self.min_y:
            self.y = self.min_y
            self.velocity = 0
        elif self.y > self.max_y:
            self.y = self.max_y
            self.velocity = 0

    def reset(self, y=None):
        self.y = y if y is not None else (self.min_y + self.max_y) / 2
        self.velocity = 0.0
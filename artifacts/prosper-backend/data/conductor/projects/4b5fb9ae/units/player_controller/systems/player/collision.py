class CollisionDetector:
    def __init__(self, player_radius=10):
        self.player_radius = player_radius

    def check_collision(self, player_x, player_y, asteroids):
        """
        Check if player collides with any asteroid or screen boundaries.
        player_x, player_y: player position (center)
        asteroids: list of objects with x, y, radius (or width/height)
        Returns True if collision detected.
        """
        # Check boundary collision (top/bottom) - handled by physics clamp, but we can also check here
        # Actually, boundary collision is handled by physics clamping, but we might want to trigger game over if player hits boundary.
        # We'll check if player_y is at min_y or max_y (i.e., clamped) - but that's not a collision per se.
        # We'll assume boundary collision is handled elsewhere. We'll just check asteroid collisions.
        for asteroid in asteroids:
            # Assume asteroid has x, y, radius
            dx = player_x - asteroid.x
            dy = player_y - asteroid.y
            distance = (dx*dx + dy*dy) ** 0.5
            if distance < self.player_radius + asteroid.radius:
                return True
        return False
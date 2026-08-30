class Projectile:
    def __init__(self, id, position, velocity):
        self.id = id
        self.position = position
        self.velocity = velocity

    def update_position(self):
        self.position += self.velocity

class HitDetection:
    def __init__(self, game_state):
        self.game_state = game_state

    def detect_hits(self, projectiles):
        # Simplified example, actual implementation depends on game logic
        hits = []
        for projectile in projectiles:
            if self.game_state.is_in_bounds(projectile.position):
                hits.append(projectile.id)
        return hits
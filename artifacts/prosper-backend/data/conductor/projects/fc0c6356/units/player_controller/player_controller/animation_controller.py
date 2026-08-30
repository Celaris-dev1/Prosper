from typing import Optional

class AnimationController:
    """Manages player animation states based on movement."""
    def __init__(self):
        self.current_state = "idle"
        self._transition_time = 0.0

    def update(self, player):
        """Update animation state based on player's velocity and grounded status."""
        # Determine if moving horizontally
        horizontal_speed = (player.velocity.x ** 2 + player.velocity.z ** 2) ** 0.5
        if not player.is_grounded:
            self.current_state = "jump" if player.velocity.y > 0 else "fall"
        elif horizontal_speed > 0.1:
            self.current_state = "run"
        else:
            self.current_state = "idle"

    def get_state(self) -> str:
        return self.current_state
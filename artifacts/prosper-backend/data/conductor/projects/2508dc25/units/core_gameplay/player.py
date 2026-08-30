"""Player entity for the game."""
from dataclasses import dataclass


@dataclass
class Player:
    """Represents the player-controlled object.

    Attributes:
        x: Horizontal position (left edge).
        y: Vertical position (top edge).
        width: Player width.
        height: Player height.
        speed: Movement speed in pixels per second.
    """

    x: float
    y: float
    width: float
    height: float
    speed: float

    def move_left(self, dt: float) -> None:
        """Move left by speed * dt, clamped to screen left edge (0)."""
        self.x = max(0.0, self.x - self.speed * dt)

    def move_right(self, dt: float, screen_width: float) -> None:
        """Move right by speed * dt, clamped to screen right edge."""
        self.x = min(screen_width - self.width, self.x + self.speed * dt)

    def update(self, dt: float, input_state: dict, screen_width: float) -> None:
        """Update player position based on input.

        Args:
            dt: Delta time in seconds.
            input_state: Dict with optional 'left' and 'right' boolean keys.
            screen_width: Width of the play area.
        """
        if input_state.get("left"):
            self.move_left(dt)
        if input_state.get("right"):
            self.move_right(dt, screen_width)
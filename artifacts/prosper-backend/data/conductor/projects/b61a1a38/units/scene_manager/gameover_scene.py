"""Game Over scene implementation."""

from .manager import Scene


class GameOverScene(Scene):
    """Scene displayed when the game ends."""

    def __init__(self, manager, score=0):
        """Initialize the game over scene.

        Args:
            manager: The scene manager instance.
            score: The final score to display.
        """
        super().__init__(manager)
        self.score = score

    def handle_event(self, event):
        """Handle input events.

        Args:
            event: The event to process.
        """
        if event.type == "keydown" and event.key == "r":
            self.manager.switch_to("game")

    def update(self, dt):
        """Update the scene state.

        Args:
            dt: Delta time since last update.
        """
        # No dynamic updates needed for a static game over screen.
        pass

    def draw(self, surface):
        """Render the scene.

        Args:
            surface: The surface to draw on.
        """
        # Placeholder drawing code.
        surface.fill((0, 0, 0))
        # In a real implementation, text would be rendered here.
        print(f"Game Over - Score: {self.score}")
"""Main gameplay scene: snake movement, food, collisions, and HUD."""

from typing import Any, Dict, Optional

from .scene import Scene


class GameScene(Scene):
    """The core gameplay loop."""

    def __init__(self, manager: "SceneManager") -> None:
        """Initialize the game scene."""
        super().__init__(manager)
        self.snake = None
        self.food = None
        self.score = 0
        self.paused = False
        self._listeners: list = []

    def create(self, data: Dict[str, Any] | None = None) -> None:
        """Set up the game world, snake, food, and HUD."""
        # Get the required systems from the manager.
        snake_core = self.manager.snake_core
        food_system = self.manager.food_system
        input_system = self.manager.input_system

        # Initialize snake and food.
        self.snake = snake_core.create_snake()
        self.food = food_system.spawn_food(self.snake.get_positions())

        # Set up input listeners.
        self._listeners.append(
            input_system.on("direction", self._handle_direction)
        )
        self._listeners.append(
            input_system.on("pause", self._toggle_pause)
        )

        # Reset score.
        self.score = 0
        self.paused = False

        # Validate that all systems are ready.
        if not self.snake or not self.food:
            raise RuntimeError("Failed to initialize game objects")

    def update(self, delta_time: float) -> None:
        """Update the game state each frame."""
        if self.paused:
            return

        # Move the snake using snake_core.
        self.manager.snake_core.move(self.snake, delta_time)

        # Check for collisions with walls or self.
        if self.manager.snake_core.check_wall_collision(self.snake) or \
           self.manager.snake_core.check_self_collision(self.snake):
            self.manager.switch_to("gameover", {"score": self.score})
            return

        # Check if snake ate food.
        if self.manager.snake_core.check_food_collision(self.snake, self.food):
            self.score += 10
            self.manager.snake_core.grow(self.snake)
            self.food = self.manager.food_system.spawn_food(
                self.snake.get_positions()
            )

        # Update HUD (simulated).
        self._update_hud()

    def destroy(self) -> None:
        """Clean up listeners and game objects."""
        for listener in self._listeners:
            self.manager.input_system.off(listener)
        self._listeners.clear()
        self.snake = None
        self.food = None
        self.objects.clear()

    def handle_resize(self, width: int, height: int) -> None:
        """Adjust game objects to new window dimensions."""
        # Validate dimensions.
        if width <= 0 or height <= 0:
            raise ValueError("Invalid resize dimensions")
        # In a real game, we'd reposition the camera or scale sprites.
        self.objects["width"] = width
        self.objects["height"] = height

    def _handle_direction(self, direction: str) -> None:
        """Handle direction input from the input system."""
        if not self.paused:
            self.manager.snake_core.set_direction(self.snake, direction)

    def _toggle_pause(self) -> None:
        """Toggle the pause state."""
        self.paused = not self.paused

    def _update_hud(self) -> None:
        """Update the score display (simulated)."""
        # In a real Phaser game, this would update a text object.
        self.objects["score"] = self.score
        self.objects["paused"] = self.paused
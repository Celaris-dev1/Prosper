"""Boot scene: loads assets and transitions to the game scene."""

from typing import Any, Dict

from .scene import Scene


class BootScene(Scene):
    """Handles asset loading and initial setup."""

    def create(self, data: Dict[str, Any] | None = None) -> None:
        """Simulate asset loading and then switch to the game scene.

        Args:
            data: Optional data (unused in boot).
        """
        # In a real Phaser game, this would load textures, audio, etc.
        # Here we simulate a short loading delay and then transition.
        self._load_assets()
        # Transition to game scene after loading.
        self.manager.switch_to("game")

    def update(self, delta_time: float) -> None:
        """No per-frame logic needed in boot."""
        pass

    def destroy(self) -> None:
        """Clean up any boot-specific resources."""
        self.objects.clear()

    def _load_assets(self) -> None:
        """Placeholder for asset loading logic."""
        # Validate that required systems are available.
        if not hasattr(self.manager, "snake_core"):
            raise RuntimeError("snake_core system not loaded")
        if not hasattr(self.manager, "food_system"):
            raise RuntimeError("food_system system not loaded")
        if not hasattr(self.manager, "input_system"):
            raise RuntimeError("input_system system not loaded")
        # Simulate loading time.
        self.objects["assets_loaded"] = True
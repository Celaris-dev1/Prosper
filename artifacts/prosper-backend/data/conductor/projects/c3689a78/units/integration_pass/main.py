"""
Entry point for the Multiplayer L3 Test 2 game.
Wires together core_gameplay and ui_system modules.
"""
import time
import os
import sys
from typing import Optional

# Import from dependent units (these must exist)
try:
    from core_gameplay import Game, GameState
    from ui_system import UIManager
    from design_subagent import ColorPalette, HUDLayout
except ImportError as e:
    sys.stderr.write(f"Failed to import required modules: {e}\n")
    sys.exit(1)

class App:
    """Main application orchestrator."""
    def __init__(self, config: Optional[dict] = None):
        self.config = config or {}
        self.game: Optional[Game] = None
        self.ui: Optional[UIManager] = None
        self.running = False
        self.clock = time.time()

    def initialize(self) -> None:
        """Set up game and UI components."""
        # Read environment variables (no hardcoded secrets)
        screen_width = int(os.getenv("SCREEN_WIDTH", "800"))
        screen_height = int(os.getenv("SCREEN_HEIGHT", "600"))
        fps = int(os.getenv("FPS", "60"))

        # Create game instance
        self.game = Game(width=screen_width, height=screen_height, fps=fps)

        # Create UI manager with design palette
        palette = ColorPalette.get_default()
        layout = HUDLayout.get_default()
        self.ui = UIManager(palette=palette, layout=layout)

        # Validate configuration
        self._validate_inputs(screen_width, screen_height, fps)

    def _validate_inputs(self, w: int, h: int, fps: int) -> None:
        """Basic input validation to prevent crashes."""
        if w <= 0 or h <= 0 or fps <= 0:
            raise ValueError("Invalid screen dimensions or FPS")

    def run(self) -> None:
        """Main game loop."""
        self.initialize()
        self.running = True
        delta_time = 0.0

        while self.running:
            frame_start = time.time()

            # Process input (delegated to game)
            self.game.handle_input()

            # Update game state
            self.game.update(delta_time)

            # Update UI (reads game state)
            self.ui.update(self.game)

            # Render (could be separated in real engine)
            self.ui.draw(self.game)

            # Check for exit condition
            if self.game.state == GameState.QUIT:
                self.running = False

            # Frame rate control
            time.sleep(max(0.0, (1.0 / self.game.fps) - (time.time() - frame_start)))
            delta_time = time.time() - frame_start

        self.shutdown()

    def shutdown(self) -> None:
        """Clean up resources."""
        self.game.cleanup()
        self.ui.cleanup()
        print("Game exited cleanly.")

if __name__ == "__main__":
    app = App()
    try:
        app.run()
    except KeyboardInterrupt:
        print("\nInterrupted by user.")
        app.shutdown()
    except Exception as e:
        sys.stderr.write(f"Fatal error: {e}\n")
        sys.exit(1)
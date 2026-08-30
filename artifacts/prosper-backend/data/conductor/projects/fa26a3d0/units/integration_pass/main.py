"""
Integration entry point for Multiplayer L3 Test.
Wires together core_gameplay, ui_system, and design_subagent.
"""

import sys
import traceback
from typing import Optional

# Import core gameplay systems
from core_gameplay import Game, Player, GameState
# Import UI systems
from ui_system import UIManager, HUD, Menu, GameOverScreen
# Import design subagent for visual consistency
from design_subagent import get_palette, get_typography, get_asset_prompts


class GameApplication:
    """
    Main application controller that orchestrates the game loop,
    UI rendering, and system integration.
    """

    def __init__(self, player_name: str = "Player1") -> None:
        """
        Initialize the game with all subsystems.

        Args:
            player_name: Name of the player for UI display.

        Raises:
            ValueError: If player_name is empty or contains invalid characters.
        """
        # Validate input (OWASP: input validation)
        if not player_name or not player_name.strip():
            raise ValueError("Player name cannot be empty.")
        if any(ch in player_name for ch in ['<', '>', '&', '"', "'"]):
            raise ValueError("Player name contains invalid characters.")

        self.player_name = player_name.strip()

        # Load design tokens (from design_subagent)
        self.palette = get_palette()
        self.typography = get_typography()
        self.asset_prompts = get_asset_prompts()

        # Initialize core gameplay
        self.game = Game(player_name=self.player_name)

        # Initialize UI system
        self.ui = UIManager(
            palette=self.palette,
            typography=self.typography,
            asset_prompts=self.asset_prompts
        )

        # Register UI screens with the game state
        self._setup_ui_handlers()

    def _setup_ui_handlers(self) -> None:
        """Connect UI events to game logic."""
        # Menu start button
        self.ui.menu.on_start = self._start_game
        # Game over retry button
        self.ui.game_over.on_retry = self._restart_game
        # Game over quit button
        self.ui.game_over.on_quit = self._quit_game

    def _start_game(self) -> None:
        """Start a new game session."""
        self.game.start()
        self.ui.show_hud()

    def _restart_game(self) -> None:
        """Restart the game after game over."""
        self.game.reset()
        self.ui.show_hud()

    def _quit_game(self) -> None:
        """Exit the application."""
        self.ui.close()
        sys.exit(0)

    def run(self) -> None:
        """
        Main game loop. Handles input, updates game state, and renders UI.
        """
        try:
            self.ui.show_menu()
            while self.ui.is_running():
                # Process input (keyboard, mouse)
                events = self.ui.poll_events()
                if events.get('quit'):
                    break

                # Update game logic only if playing
                if self.game.state == GameState.PLAYING:
                    self.game.update(events)
                    self.ui.hud.update(
                        score=self.game.score,
                        coins=self.game.coins,
                        lives=self.game.lives,
                        level=self.game.level
                    )
                    # Check for game over
                    if self.game.state == GameState.GAME_OVER:
                        self.ui.show_game_over(self.game.score)

                # Render frame
                self.ui.render(self.game)
        except Exception as e:
            # Log error and exit gracefully
            traceback.print_exc()
            print(f"Fatal error: {e}", file=sys.stderr)
            sys.exit(1)

    def __del__(self) -> None:
        """Cleanup on destruction."""
        if hasattr(self, 'ui'):
            self.ui.close()


def main() -> None:
    """
    Entry point for the application.
    Reads player name from command line args (optional).
    """
    player_name = "Player1"
    if len(sys.argv) > 1:
        player_name = sys.argv[1]

    app = GameApplication(player_name)
    app.run()


if __name__ == "__main__":
    main()
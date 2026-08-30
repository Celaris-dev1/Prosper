"""
Neon Platformer - Integration Entry Point
=========================================
Wires together the player controller, level system, enemy AI, and design assets.
Provides the main game loop and state management (menu, playing, game over).

Usage:
    python main.py

Environment variables (optional):
    SCREEN_WIDTH  (default: 800)
    SCREEN_HEIGHT (default: 600)
    FPS           (default: 60)
    LEVEL_FILE    (path to level JSON, default: "levels/level1.json")
"""

import os
import sys
import pygame
from typing import Optional, Dict, Any

# Import subsystems (assumed to be in the same package)
from player_controller import PlayerController
from level_system import LevelSystem
from enemy_ai import EnemyAI
from design_subagent import DesignAssets  # Provides sprites, background, etc.

# ----------------------------------------------------------------------
# Configuration helpers
# ----------------------------------------------------------------------
def _get_env_int(name: str, default: int) -> int:
    """Read an integer from environment with fallback."""
    try:
        return int(os.environ.get(name, default))
    except (TypeError, ValueError):
        return default

def _get_env_str(name: str, default: str) -> str:
    """Read a string from environment with fallback."""
    return os.environ.get(name, default)

# ----------------------------------------------------------------------
# Main Game Class
# ----------------------------------------------------------------------
class NeonPlatformer:
    """Central game controller that integrates all subsystems."""

    def __init__(self) -> None:
        # Read configuration
        self.screen_width = _get_env_int("SCREEN_WIDTH", 800)
        self.screen_height = _get_env_int("SCREEN_HEIGHT", 600)
        self.fps = _get_env_int("FPS", 60)
        self.level_file = _get_env_str("LEVEL_FILE", "levels/level1.json")

        # Initialize pygame
        pygame.init()
        self.screen = pygame.display.set_mode((self.screen_width, self.screen_height))
        pygame.display.set_caption("Neon Platformer")
        self.clock = pygame.time.Clock()

        # Load design assets (sprites, backgrounds)
        self.assets = DesignAssets()

        # Instantiate subsystems
        self.player = PlayerController()
        self.level = LevelSystem(self.level_file)
        self.enemy_ai = EnemyAI(self.level)

        # Game state
        self.state = "menu"  # menu, playing, gameover
        self.score = 0
        self.game_over_message = ""

        # Ensure all subsystems are properly initialized
        self._validate_integration()

    def _validate_integration(self) -> None:
        """Check that all subsystems are compatible (e.g., level bounds match player)."""
        if not hasattr(self.player, "position"):
            raise RuntimeError("PlayerController must expose a 'position' attribute.")
        if not hasattr(self.level, "tilemap"):
            raise RuntimeError("LevelSystem must expose a 'tilemap' attribute.")
        if not hasattr(self.enemy_ai, "enemies"):
            raise RuntimeError("EnemyAI must expose an 'enemies' list.")
        # Additional checks could be added here.

    # ------------------------------------------------------------------
    # Game Loop
    # ------------------------------------------------------------------
    def run(self) -> None:
        """Main game loop."""
        running = True
        while running:
            # Event handling
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                elif event.type == pygame.KEYDOWN:
                    self._handle_key_down(event.key)

            # Update based on state
            if self.state == "playing":
                self._update_game()
            elif self.state == "menu":
                self._update_menu()
            elif self.state == "gameover":
                self._update_gameover()

            # Render
            self._render()

            # Cap FPS
            self.clock.tick(self.fps)

        pygame.quit()
        sys.exit(0)

    def _handle_key_down(self, key: int) -> None:
        """Handle keyboard input for navigation and gameplay."""
        if self.state == "menu":
            if key == pygame.K_RETURN or key == pygame.K_SPACE:
                self._start_new_game()
        elif self.state == "gameover":
            if key == pygame.K_RETURN or key == pygame.K_SPACE:
                self.state = "menu"
        elif self.state == "playing":
            # Delegate to player controller
            self.player.handle_key_down(key)

    def _start_new_game(self) -> None:
        """Reset all subsystems and start a new run."""
        self.score = 0
        self.player.reset()
        self.level.load(self.level_file)
        self.enemy_ai.reset(self.level)
        self.state = "playing"

    def _update_game(self) -> None:
        """Update all dynamic entities during active play."""
        # Player movement (input already handled via key events)
        self.player.update(self.level)

        # Enemy AI updates
        self.enemy_ai.update(self.player)

        # Check collisions between player and enemies
        if self.enemy_ai.check_collision(self.player):
            self._game_over("You were caught by an enemy!")

        # Collect gems (if level system supports)
        if hasattr(self.level, "collect_gem"):
            if self.level.collect_gem(self.player.position):
                self.score += 10

        # Check win condition (reaching flag)
        if hasattr(self.level, "is_flag_reached"):
            if self.level.is_flag_reached(self.player.position):
                self._game_over("You reached the flag! Victory!")
                # Could transition to next level, but for simplicity we end.

    def _update_menu(self) -> None:
        """Animate menu background or simple effects."""
        # For now, no dynamic updates.
        pass

    def _update_gameover(self) -> None:
        """Animate game over screen (e.g., fade)."""
        pass

    def _render(self) -> None:
        """Draw everything to the screen."""
        self.screen.fill((0, 0, 0))  # black background

        if self.state == "menu":
            self._render_menu()
        elif self.state == "playing":
            self._render_game()
        elif self.state == "gameover":
            self._render_gameover()

        pygame.display.flip()

    def _render_menu(self) -> None:
        """Draw menu text."""
        font = pygame.font.Font(None, 74)
        title = font.render("NEON PLATFORMER", True, (255, 255, 0))
        self.screen.blit(title, (self.screen_width // 2 - title.get_width() // 2, 150))

        font_small = pygame.font.Font(None, 36)
        prompt = font_small.render("Press ENTER to start", True, (255, 255, 255))
        self.screen.blit(prompt, (self.screen_width // 2 - prompt.get_width() // 2, 300))

    def _render_game(self) -> None:
        """Draw level, player, enemies, and HUD."""
        # Draw parallax background
        self.assets.draw_background(self.screen, self.player.position)

        # Draw level tilemap
        self.level.draw(self.screen)

        # Draw enemies
        self.enemy_ai.draw(self.screen)

        # Draw player
        self.player.draw(self.screen)

        # Draw HUD (score)
        font = pygame.font.Font(None, 36)
        score_text = font.render(f"Score: {self.score}", True, (255, 255, 255))
        self.screen.blit(score_text, (10, 10))

    def _render_gameover(self) -> None:
        """Draw game over screen with message."""
        font = pygame.font.Font(None, 74)
        title = font.render("GAME OVER", True, (255, 0, 0))
        self.screen.blit(title, (self.screen_width // 2 - title.get_width() // 2, 150))

        font_small = pygame.font.Font(None, 36)
        msg = font_small.render(self.game_over_message, True, (255, 255, 255))
        self.screen.blit(msg, (self.screen_width // 2 - msg.get_width() // 2, 250))

        prompt = font_small.render("Press ENTER for menu", True, (255, 255, 255))
        self.screen.blit(prompt, (self.screen_width // 2 - prompt.get_width() // 2, 350))

    def _game_over(self, message: str) -> None:
        """Transition to game-over state."""
        self.game_over_message = message
        self.state = "gameover"

# ----------------------------------------------------------------------
# Entry Point
# ----------------------------------------------------------------------
if __name__ == "__main__":
    try:
        game = NeonPlatformer()
        game.run()
    except Exception as e:
        print(f"Fatal error: {e}", file=sys.stderr)
        sys.exit(1)
"""
Neon Platformer v3 - Integration Entry Point
Wires together design, player, level, and enemy systems.
"""

import sys
import traceback
from typing import Optional

# Import systems (assumed to be in the same package)
try:
    from design_subagent import DesignSystem
    from player_controller import PlayerController
    from level_system import LevelSystem
    from enemy_ai import EnemyAI
except ImportError as e:
    print(f"FATAL: Missing system module: {e}")
    sys.exit(1)


class Game:
    """Main game orchestrator."""

    def __init__(self, config: Optional[dict] = None):
        """
        Initialize all subsystems.
        :param config: Optional game configuration (e.g., from JSON).
        """
        self.config = config or {}
        self.running = False

        # Initialize subsystems in dependency order
        self.design = DesignSystem(self.config.get("design", {}))
        self.player = PlayerController(self.config.get("player", {}))
        self.level = LevelSystem(self.config.get("level", {}))
        self.enemies = EnemyAI(self.config.get("enemy", {}))

        # Wire event callbacks (cross-system integration)
        self._wire_events()

    def _wire_events(self):
        """Connect signals between systems."""
        # Player collision with enemies -> damage
        self.player.on_hit = self.enemies.resolve_hit
        # Level completion -> next level
        self.level.on_complete = self.load_next_level
        # Enemy spawns -> add to level
        self.enemies.on_spawn = self.level.add_entity

    def load_next_level(self):
        """Advance to the next level."""
        try:
            next_level = self.level.get_next_level_id()
            self.level.load(next_level)
            self.player.reset_position()
            self.enemies.reset_for_level(next_level)
            print(f"Loaded level {next_level}")
        except Exception as e:
            print(f"Failed to load next level: {e}")
            self.running = False

    def run(self):
        """Main game loop."""
        self.running = True
        while self.running:
            try:
                # Input handling (delegated to player)
                self.player.handle_input()

                # Update game state
                self.enemies.update(self.player)
                self.level.update(self.player)
                self.player.update(self.level.gravity)

                # Render (delegated to design)
                self.design.render(self.level, self.player, self.enemies)

                # Frame rate control
                self._tick()
            except KeyboardInterrupt:
                print("Game interrupted by user.")
                break
            except Exception as e:
                print(f"Runtime error: {e}")
                traceback.print_exc()
                self.running = False

    def _tick(self):
        """Simple frame rate limiter (30 FPS)."""
        import time
        time.sleep(1 / 30)


def main():
    """Entry point."""
    # Load configuration from environment or defaults
    config = {
        "design": {"theme": "neon", "palette": "default"},
        "player": {"speed": 200, "jump_force": 400},
        "level": {"start": 1, "tilemap": "level1.tmx"},
        "enemy": {"pool_size": 20, "aggro_radius": 150},
    }
    game = Game(config)
    game.run()


if __name__ == "__main__":
    main()
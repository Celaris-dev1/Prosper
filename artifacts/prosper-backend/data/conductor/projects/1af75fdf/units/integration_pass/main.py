#!/usr/bin/env python3
"""
Integration entry point for Roguelike Dungeon v2.
Wires together player_controller, combat_system, enemy_ai, and design_subagent.
"""
import os
import sys
import time
from typing import Optional

# Import subsystems (assumed to be in the same package/directory)
try:
    from player_controller import PlayerController
    from combat_system import CombatSystem
    from enemy_ai import EnemyAI
    from design_subagent import DesignPalette
except ImportError as e:
    print(f"FATAL: Missing subsystem module: {e}", file=sys.stderr)
    sys.exit(1)


class Game:
    """Main game orchestrator."""
    def __init__(self, config: Optional[dict] = None):
        self.config = config or {}
        self.running = False
        self.dt = 0.0

        # Initialize subsystems
        self.palette = DesignPalette(theme=self.config.get("theme", "dark"))
        self.player = PlayerController(
            x=self.config.get("player_x", 100),
            y=self.config.get("player_y", 100),
            speed=self.config.get("player_speed", 200),
            palette=self.palette
        )
        self.combat = CombatSystem(
            player=self.player,
            palette=self.palette,
            projectile_speed=self.config.get("projectile_speed", 400)
        )
        self.enemies = EnemyAI(
            player=self.player,
            combat=self.combat,
            palette=self.palette,
            difficulty=self.config.get("difficulty", "normal")
        )

        # Validate config inputs
        self._validate_config()

    def _validate_config(self):
        """Sanitize and validate config values."""
        required = ["player_x", "player_y", "player_speed", "projectile_speed"]
        for key in required:
            if key in self.config and not isinstance(self.config[key], (int, float)):
                raise ValueError(f"Config key '{key}' must be numeric")
        if "difficulty" in self.config and self.config["difficulty"] not in ["easy", "normal", "hard"]:
            raise ValueError("Invalid difficulty level")

    def _handle_input(self):
        """Process keyboard input (simple arrow keys + space for attack)."""
        # In a real game this would read from a keyboard buffer.
        # For integration, we simulate via a method call.
        # PlayerController already handles its own input; we just ensure it's updated.
        self.player.update_input()

    def _update(self):
        """Update all subsystems."""
        self.player.update(self.dt)
        self.combat.update(self.dt)
        self.enemies.update(self.dt)

    def run(self):
        """Main game loop."""
        self.running = True
        print("Game starting. Press Ctrl+C to quit.")
        try:
            while self.running:
                start = time.time()
                self._handle_input()
                self._update()
                # Render would go here (using palette for HUD)
                # For integration, we just print a debug line
                print(f"Player pos: {self.player.x:.1f}, {self.player.y:.1f}")
                time.sleep(0.05)
                self.dt = time.time() - start
        except KeyboardInterrupt:
            print("\nGame stopped.")
        finally:
            self.running = False


def load_config_from_env() -> dict:
    """Load configuration from environment variables with defaults."""
    cfg = {
        "player_x": int(os.getenv("PLAYER_X", "100")),
        "player_y": int(os.getenv("PLAYER_Y", "100")),
        "player_speed": int(os.getenv("PLAYER_SPEED", "200")),
        "projectile_speed": int(os.getenv("PROJECTILE_SPEED", "400")),
        "difficulty": os.getenv("DIFFICULTY", "normal"),
        "theme": os.getenv("THEME", "dark"),
    }
    # Validate numeric env vars
    for key in ["player_x", "player_y", "player_speed", "projectile_speed"]:
        try:
            int(cfg[key])
        except ValueError:
            print(f"Invalid numeric env var {key}: {cfg[key]}", file=sys.stderr)
            sys.exit(1)
    return cfg


def main():
    """Entry point."""
    config = load_config_from_env()
    game = Game(config)
    game.run()


if __name__ == "__main__":
    main()
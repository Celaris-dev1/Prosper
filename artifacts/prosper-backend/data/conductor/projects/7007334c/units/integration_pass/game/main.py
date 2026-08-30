"""Entry point for Neon Platformer."""

import sys
from config import GameConfig
from game import Game

def main() -> None:
    """Initialize and run the game."""
    try:
        config = GameConfig.from_env()
    except ValueError as e:
        print(f"Configuration error: {e}", file=sys.stderr)
        sys.exit(1)

    game = Game(config)
    game.run()

if __name__ == "__main__":
    main()
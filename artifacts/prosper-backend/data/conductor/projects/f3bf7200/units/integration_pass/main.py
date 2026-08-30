#!/usr/bin/env python3
"""
Neon Platformer v2 - Entry Point
Integrates all systems and starts the game loop.
"""

import sys
import pygame
from game.integration import Game

def main() -> int:
    """Initialize and run the game."""
    try:
        game = Game()
        game.run()
        return 0
    except Exception as e:
        print(f"Fatal error: {e}", file=sys.stderr)
        return 1

if __name__ == "__main__":
    sys.exit(main())
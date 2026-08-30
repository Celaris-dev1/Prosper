#!/usr/bin/env python3
"""
Roguelike Dungeon - Entry Point
"""
import sys
import logging
from config import load_config, validate_config
from game import Game

def main():
    logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
    logger = logging.getLogger(__name__)
    try:
        config = load_config()
        validate_config(config)
        game = Game(config)
        game.run()
    except Exception as e:
        logger.exception("Fatal error during game initialization or execution")
        sys.exit(1)

if __name__ == "__main__":
    main()
"""Integration tests for the game systems."""

import sys
import os
import pytest

# Add project root to path so modules are importable
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from game.config import GameConfig
from game.integration import validate_system_imports, create_player_and_level, attach_enemy_spawner
from game.game import Game

def test_imports():
    """All subsystem modules must be importable."""
    validate_system_imports()

def test_config_from_env():
    """Config must load from environment with defaults."""
    # Ensure environment is clean
    for key in ["GAME_WIDTH", "GAME_HEIGHT", "GAME_FPS", "LEVEL_DIR", "LOG_LEVEL"]:
        os.environ.pop(key, None)
    config = GameConfig.from_env()
    assert config.width == 1280
    assert config.height == 720
    assert config.fps == 60
    assert config.level_dir == "levels/"
    assert config.log_level == "INFO"

def test_game_initialization(tmp_path):
    """Game object must initialize systems without errors."""
    # Create a minimal level directory
    level_dir = tmp_path / "levels"
    level_dir.mkdir()
    # Placeholder: we assume level_system can load from a directory; for test we just pass path
    os.environ["GAME_WIDTH"] = "800"
    os.environ["GAME_HEIGHT"] = "600"
    os.environ["GAME_FPS"] = "30"
    os.environ["LEVEL_DIR"] = str(level_dir)
    os.environ["LOG_LEVEL"] = "DEBUG"

    config = GameConfig.from_env()
    game = Game(config)
    game.initialize_systems()
    assert game.player is not None
    assert game.level is not None
    assert game.enemy_spawner is not None

# Note: Full game loop not tested to avoid blocking.
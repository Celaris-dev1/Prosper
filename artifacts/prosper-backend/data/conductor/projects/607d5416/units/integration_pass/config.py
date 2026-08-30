"""
Configuration management for Roguelike Dungeon.
Loads environment variables and provides defaults.
"""
import os
from typing import Dict, Any

def load_config() -> Dict[str, Any]:
    """Load configuration from environment variables with defaults."""
    config = {
        "game": {
            "title": os.getenv("GAME_TITLE", "Roguelike Dungeon"),
            "width": int(os.getenv("GAME_WIDTH", "800")),
            "height": int(os.getenv("GAME_HEIGHT", "600")),
            "fps": int(os.getenv("GAME_FPS", "60")),
            "fullscreen": os.getenv("GAME_FULLSCREEN", "false").lower() == "true",
        },
        "player": {
            "start_hp": int(os.getenv("PLAYER_START_HP", "100")),
            "start_gold": int(os.getenv("PLAYER_START_GOLD", "50")),
            "start_level": int(os.getenv("PLAYER_START_LEVEL", "1")),
        },
        "combat": {
            "damage_multiplier": float(os.getenv("COMBAT_DAMAGE_MULTIPLIER", "1.0")),
            "crit_chance": float(os.getenv("COMBAT_CRIT_CHANCE", "0.1")),
        },
        "enemy": {
            "spawn_rate": float(os.getenv("ENEMY_SPAWN_RATE", "0.5")),
            "max_enemies": int(os.getenv("ENEMY_MAX", "20")),
            "difficulty_scale": float(os.getenv("ENEMY_DIFFICULTY_SCALE", "1.0")),
        },
        "design": {
            "asset_pack": os.getenv("DESIGN_ASSET_PACK", "default"),
        },
        "log_level": os.getenv("LOG_LEVEL", "INFO"),
    }
    return config

def validate_config(config: Dict[str, Any]) -> None:
    """Validate configuration values."""
    game_cfg = config["game"]
    if game_cfg["width"] <= 0 or game_cfg["height"] <= 0:
        raise ValueError("Game dimensions must be positive")
    if game_cfg["fps"] <= 0:
        raise ValueError("FPS must be positive")
    if config["player"]["start_hp"] <= 0:
        raise ValueError("Player start HP must be positive")
    if config["combat"]["damage_multiplier"] <= 0:
        raise ValueError("Damage multiplier must be positive")
    if config["enemy"]["max_enemies"] <= 0:
        raise ValueError("Max enemies must be positive")
    if not 0 <= config["combat"]["crit_chance"] <= 1:
        raise ValueError("Crit chance must be between 0 and 1")
    if config["enemy"]["spawn_rate"] < 0:
        raise ValueError("Enemy spawn rate cannot be negative")
    if config["enemy"]["difficulty_scale"] <= 0:
        raise ValueError("Difficulty scale must be positive")
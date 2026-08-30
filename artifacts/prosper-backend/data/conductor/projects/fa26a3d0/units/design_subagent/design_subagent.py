"""
Design Subagent Service

Generates genre-aware design specifications for the Multiplayer L3 Test project.
Provides consistent color palettes, HUD layouts, typography, and asset prompts
for downstream systems.

This module is self-contained and has no external dependencies.
"""

from typing import Dict, List, Any
import re

# -----------------------------------------------------------------------------
# Validation
# -----------------------------------------------------------------------------

_ALLOWED_GENRES = {"platformer", "shooter", "rpg", "puzzle", "racing"}

def _validate_genre(genre: str) -> str:
    """
    Validate and normalize the genre string.

    Args:
        genre: The genre name.

    Returns:
        Normalized genre (lowercase).

    Raises:
        ValueError: If genre is not a non-empty string or not in allowed set.
    """
    if not isinstance(genre, str):
        raise ValueError("genre must be a string")
    genre = genre.strip().lower()
    if not genre:
        raise ValueError("genre cannot be empty")
    if genre not in _ALLOWED_GENRES:
        raise ValueError(f"genre must be one of {sorted(_ALLOWED_GENRES)}")
    return genre

# -----------------------------------------------------------------------------
# Design Data Generators
# -----------------------------------------------------------------------------

def generate_color_palette(genre: str) -> Dict[str, List[str]]:
    """
    Generate a color palette for the given genre.

    Args:
        genre: The game genre.

    Returns:
        Dictionary with 'primary', 'secondary', 'accent', 'background', 'ui' lists.
    """
    genre = _validate_genre(genre)

    palettes = {
        "platformer": {
            "primary": ["#FF6B35", "#F7C948", "#4ECDC4"],
            "secondary": ["#2C3E50", "#34495E", "#1ABC9C"],
            "accent": ["#E74C3C", "#F39C12", "#9B59B6"],
            "background": ["#1E272E", "#2C3E50", "#0F0F0F"],
            "ui": ["#FFFFFF", "#ECF0F1", "#BDC3C7"]
        },
        "shooter": {
            "primary": ["#C0392B", "#E67E22", "#F1C40F"],
            "secondary": ["#2C3E50", "#34495E", "#7F8C8D"],
            "accent": ["#16A085", "#27AE60", "#2980B9"],
            "background": ["#1A1A2E", "#16213E", "#0F3460"],
            "ui": ["#FFFFFF", "#EAECEE", "#D5DBDB"]
        },
        "rpg": {
            "primary": ["#8E44AD", "#9B59B6", "#6C3483"],
            "secondary": ["#2E4053", "#1C2833", "#5D6D7E"],
            "accent": ["#F1C40F", "#E67E22", "#16A085"],
            "background": ["#17202A", "#1B2631", "#212F3D"],
            "ui": ["#FFFFFF", "#FDFEFE", "#D5D8DC"]
        },
        "puzzle": {
            "primary": ["#3498DB", "#5DADE2", "#85C1E9"],
            "secondary": ["#2C3E50", "#34495E", "#1F618D"],
            "accent": ["#F5B041", "#F7DC6F", "#E74C3C"],
            "background": ["#F4F6F7", "#E5E8E8", "#D5DBDB"],
            "ui": ["#17202A", "#2C3E50", "#1C2833"]
        },
        "racing": {
            "primary": ["#E74C3C", "#C0392B", "#FF5733"],
            "secondary": ["#2C3E50", "#1C2833", "#212F3D"],
            "accent": ["#F1C40F", "#E67E22", "#2ECC71"],
            "background": ["#0E0E0E", "#1A1A1A", "#282828"],
            "ui": ["#FFFFFF", "#ECF0F1", "#BDC3C7"]
        }
    }
    return palettes[genre]

def generate_hud_layout(genre: str) -> Dict[str, Any]:
    """
    Generate a HUD layout specification for the given genre.

    Args:
        genre: The game genre.

    Returns:
        Dictionary with layout structure and element positions.
    """
    genre = _validate_genre(genre)

    base_layout = {
        "health_bar": {"position": "top-left", "size": [200, 20]},
        "score": {"position": "top-right", "size": [150, 30]},
        "minimap": {"position": "top-right", "size": [150, 150]},
        "inventory": {"position": "bottom-right", "size": [300, 100]},
        "message_log": {"position": "bottom-left", "size": [300, 150]},
        "interaction_prompt": {"position": "center", "size": [200, 50]}
    }

    if genre == "platformer":
        base_layout["coin_counter"] = {"position": "top-right", "size": [100, 30]}
        base_layout["powerup_icons"] = {"position": "top-left", "size": [150, 50]}
        base_layout.pop("minimap")
    elif genre == "shooter":
        base_layout["ammo_counter"] = {"position": "bottom-right", "size": [100, 30]}
        base_layout["crosshair"] = {"position": "center", "size": [20, 20]}
        base_layout["kill_feed"] = {"position": "top-center", "size": [300, 100]}
        base_layout.pop("inventory")
    elif genre == "rpg":
        base_layout["quest_tracker"] = {"position": "top-center", "size": [200, 200]}
        base_layout["skill_bar"] = {"position": "bottom-center", "size": [200, 50]}
        base_layout["character_stats"] = {"position": "left", "size": [150, 200]}
    elif genre == "puzzle":
        base_layout["hint_counter"] = {"position": "top-right", "size": [100, 30]}
        base_layout["level_timer"] = {"position": "top-center", "size": [100, 30]}
        base_layout.pop("minimap")
        base_layout.pop("inventory")
    elif genre == "racing":
        base_layout["speedometer"] = {"position": "bottom-right", "size": [120, 120]}
        base_layout["lap_counter"] = {"position": "top-left", "size": [100, 30]}
        base_layout["position"] = {"position": "top-center", "size": [100, 30]}
        base_layout.pop("inventory")
        base_layout.pop("message_log")

    return base_layout

def generate_typography(genre: str) -> Dict[str, Any]:
    """
    Generate typography specifications for the given genre.

    Args:
        genre: The game genre.

    Returns:
        Dictionary with font family, sizes, and weights.
    """
    genre = _validate_genre(genre)

    base = {
        "font_family": "Arial, sans-serif",
        "title_size": 48,
        "subtitle_size": 32,
        "body_size": 18,
        "ui_size": 14,
        "bold_weight": "bold",
        "normal_weight": "normal"
    }

    if genre == "platformer":
        base["font_family"] = "Press Start 2P, monospace"
        base["title_size"] = 36
        base["subtitle_size"] = 24
        base["body_size"] = 16
        base["ui_size"] = 12
    elif genre == "shooter":
        base["font_family"] = "Impact, sans-serif"
        base["title_size"] = 56
        base["subtitle_size"] = 40
        base["body_size"] = 20
        base["ui_size"] = 16
    elif genre == "rpg":
        base["font_family"] = "Georgia, serif"
        base["title_size"] = 44
        base["subtitle_size"] = 30
        base["body_size"] = 18
        base["ui_size"] = 14
    elif genre == "puzzle":
        base["font_family"] = "Verdana, sans-serif"
        base["title_size"] = 40
        base["subtitle_size"] = 28
        base["body_size"] = 18
        base["ui_size"] = 14
    elif genre == "racing":
        base["font_family"] = "Orbitron, monospace"
        base["title_size"] = 60
        base["subtitle_size"] = 40
        base["body_size"] = 22
        base["ui_size"] = 16

    return base

def generate_asset_prompts(genre: str) -> List[str]:
    """
    Generate asset generation prompts for the given genre.

    Args:
        genre: The game genre.

    Returns:
        List of prompt strings for AI asset generation.
    """
    genre = _validate_genre(genre)

    common_prompts = [
        "Player character sprite sheet, 4 directions, 8 frames each, transparent background",
        "Tile set for environment, 16x16 tiles, seamless",
        "Enemy sprites, 4 directions, 4 frames each",
        "UI icons for health, score, inventory",
        "Background parallax layers, 1920x1080"
    ]

    if genre == "platformer":
        prompts = [
            "Platform tiles, grass, stone, wood, 32x32",
            "Coin sprite, spinning animation",
            "Power-up icons: mushroom, star, fire flower",
            "Checkpoint flag",
            "Background clouds and mountains"
        ]
    elif genre == "shooter":
        prompts = [
            "Weapon sprites: pistol, rifle, shotgun",
            "Bullet and projectile sprites",
            "Explosion particle effects",
            "Ammo pickups",
            "Blood splatter effects"
        ]
    elif genre == "rpg":
        prompts = [
            "Character portrait set",
            "Inventory item icons",
            "Magic spell effect animations",
            "Quest marker icons",
            "Dialogue box background"
        ]
    elif genre == "puzzle":
        prompts = [
            "Block and gem sprites",
            "Special block types (bomb, rainbow)",
            "Score multiplier icons",
            "Level complete banner",
            "Timer bar graphics"
        ]
    elif genre == "racing":
        prompts = [
            "Car sprite set, top-down view",
            "Track tiles and obstacles",
            "Speed boost icons",
            "Lap counter graphics",
            "Finish line flag"
        ]
    else:
        prompts = []

    return common_prompts + prompts

def generate_full_design_spec(genre: str) -> Dict[str, Any]:
    """
    Generate the complete design specification for a genre.

    Args:
        genre: The game genre.

    Returns:
        Dictionary containing all design components.
    """
    return {
        "genre": _validate_genre(genre),
        "color_palette": generate_color_palette(genre),
        "hud_layout": generate_hud_layout(genre),
        "typography": generate_typography(genre),
        "asset_prompts": generate_asset_prompts(genre)
    }

# -----------------------------------------------------------------------------
# Usage Example (commented out)
# -----------------------------------------------------------------------------
# if __name__ == "__main__":
#     spec = generate_full_design_spec("platformer")
#     print(spec["color_palette"])
#     print(spec["hud_layout"])
#     print(spec["typography"])
#     print(spec["asset_prompts"][:3])
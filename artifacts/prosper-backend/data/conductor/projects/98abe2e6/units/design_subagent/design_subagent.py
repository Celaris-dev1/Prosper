"""
Design Subagent Service

Generates genre-aware design specifications including color palette, HUD layout,
typography, and asset prompts. This service is consumed by downstream systems
for visual consistency in game development.

The service uses predefined design templates for supported genres and provides
a fallback for unknown genres. Input validation prevents malformed requests.
"""

from typing import Dict, Any, Optional

# Supported genres and their design specifications.
# Each spec contains:
# - color_palette: list of hex color strings (primary, secondary, accent, background, UI)
# - hud_layout: dict describing HUD element positions and styles
# - typography: dict with font family, sizes, weights
# - asset_prompts: dict with prompts for generating art assets (e.g., for AI image generation)
_DESIGN_TEMPLATES: Dict[str, Dict[str, Any]] = {
    "space_shooter": {
        "color_palette": {
            "primary": "#00E5FF",
            "secondary": "#FF4081",
            "accent": "#FFD740",
            "background": "#0D0D1A",
            "ui": "#1A1A2E"
        },
        "hud_layout": {
            "score": {"position": "top-left", "font_size": 24, "color": "#FFFFFF"},
            "health": {"position": "top-right", "font_size": 20, "color": "#FF5252"},
            "level": {"position": "top-center", "font_size": 28, "color": "#FFD740"},
            "boss_health": {"position": "top-center", "offset_y": 40, "font_size": 18, "color": "#FF4081"}
        },
        "typography": {
            "font_family": "Orbitron, sans-serif",
            "title_size": 48,
            "subtitle_size": 32,
            "body_size": 18,
            "weight": "bold"
        },
        "asset_prompts": {
            "player_ship": "Stylized futuristic spaceship, neon cyan and magenta accents, sleek design, side-view, 2D game asset",
            "enemy_ship": "Hostile alien spaceship, dark purple with glowing red details, aggressive shape, side-view, 2D game asset",
            "bullet": "Energy bolt, glowing cyan, small and fast, 2D game asset",
            "background": "Deep space with stars and nebula, dark blue/purple gradient, parallax layers, 2D game background"
        }
    },
    "fantasy_rpg": {
        "color_palette": {
            "primary": "#8B5A2B",
            "secondary": "#228B22",
            "accent": "#FFD700",
            "background": "#2F1B0E",
            "ui": "#3E2723"
        },
        "hud_layout": {
            "health": {"position": "bottom-left", "font_size": 20, "color": "#FF5252"},
            "mana": {"position": "bottom-left", "offset_y": 30, "font_size": 20, "color": "#448AFF"},
            "inventory": {"position": "bottom-center", "font_size": 16, "color": "#FFFFFF"},
            "quest_log": {"position": "top-right", "font_size": 18, "color": "#FFD700"}
        },
        "typography": {
            "font_family": "MedievalSharp, serif",
            "title_size": 44,
            "subtitle_size": 28,
            "body_size": 16,
            "weight": "normal"
        },
        "asset_prompts": {
            "player_character": "Medieval knight in shining armor, fantasy style, full body, 2D game asset",
            "enemy": "Goblin with crude weapon, dark green skin, fantasy style, 2D game asset",
            "sword": "Ornate longsword with glowing runes, fantasy style, 2D game asset",
            "background": "Enchanted forest with ancient trees and magical light, fantasy style, 2D game background"
        }
    },
    "cyberpunk": {
        "color_palette": {
            "primary": "#FF6EC7",
            "secondary": "#00F0FF",
            "accent": "#FFD700",
            "background": "#1A0B2E",
            "ui": "#2D1B4E"
        },
        "hud_layout": {
            "health": {"position": "bottom-left", "font_size": 18, "color": "#FF5252"},
            "stamina": {"position": "bottom-left", "offset_y": 28, "font_size": 18, "color": "#00F0FF"},
            "minimap": {"position": "top-right", "font_size": 14, "color": "#FFFFFF"},
            "objective": {"position": "top-center", "font_size": 22, "color": "#FFD700"}
        },
        "typography": {
            "font_family": "Rajdhani, sans-serif",
            "title_size": 52,
            "subtitle_size": 30,
            "body_size": 16,
            "weight": "bold"
        },
        "asset_prompts": {
            "player": "Cyberpunk mercenary with neon cybernetic implants, futuristic city backdrop, 2D game asset",
            "enemy": "Cyborg gang member with glowing eyes, cyberpunk style, 2D game asset",
            "weapon": "Futuristic plasma pistol with neon glow, cyberpunk style, 2D game asset",
            "background": "Neon-lit rain-soaked city street, cyberpunk atmosphere, 2D game background"
        }
    }
}

# Default fallback design for unknown genres.
_DEFAULT_TEMPLATE: Dict[str, Any] = {
    "color_palette": {
        "primary": "#FFFFFF",
        "secondary": "#CCCCCC",
        "accent": "#FF0000",
        "background": "#000000",
        "ui": "#333333"
    },
    "hud_layout": {
        "score": {"position": "top-left", "font_size": 20, "color": "#FFFFFF"},
        "health": {"position": "top-right", "font_size": 20, "color": "#FF5252"}
    },
    "typography": {
        "font_family": "Arial, sans-serif",
        "title_size": 36,
        "subtitle_size": 24,
        "body_size": 14,
        "weight": "normal"
    },
    "asset_prompts": {
        "player": "Generic player character, simple design, 2D game asset",
        "enemy": "Generic enemy, simple design, 2D game asset",
        "background": "Generic game background, neutral colors, 2D game background"
    }
}


def generate_design_spec(genre: str) -> Dict[str, Any]:
    """
    Generate a design specification for a given genre.

    Args:
        genre (str): The game genre (case-insensitive). Supported genres:
            "space_shooter", "fantasy_rpg", "cyberpunk".

    Returns:
        Dict[str, Any]: A dictionary containing color_palette, hud_layout,
            typography, and asset_prompts.

    Raises:
        ValueError: If genre is not a string or is empty.
    """
    if not isinstance(genre, str) or not genre.strip():
        raise ValueError("Genre must be a non-empty string.")

    # Normalize genre to lowercase and replace spaces with underscores for matching.
    normalized_genre = genre.strip().lower().replace(" ", "_")

    # Retrieve template or fallback.
    template = _DESIGN_TEMPLATES.get(normalized_genre, _DEFAULT_TEMPLATE)

    # Return a deep copy to prevent mutation of the global templates.
    import copy
    return copy.deepcopy(template)


def list_supported_genres() -> list:
    """
    Return a list of supported genre identifiers.

    Returns:
        list: Supported genre keys (lowercase, underscore-separated).
    """
    return list(_DESIGN_TEMPLATES.keys())


# Example usage (commented out to avoid execution):
# if __name__ == "__main__":
#     spec = generate_design_spec("space_shooter")
#     print(spec["color_palette"]["primary"])  # #00E5FF
#     print(list_supported_genres())  # ['space_shooter', 'fantasy_rpg', 'cyberpunk']
from typing import Dict, List
from .models import ColorPalette, HUDLayout, Typography, AssetPrompt, DesignSpec

# Genre-specific design data
_GENRE_DESIGNS: Dict[str, Dict] = {
    "platformer": {
        "palette": {
            "primary": "#FF6B35",
            "secondary": "#4ECDC4",
            "accent": "#FFE66D",
            "background": "#1A1A2E",
            "foreground": "#FFFFFF",
            "danger": "#E63946",
            "success": "#2A9D8F",
        },
        "hud": {
            "health_position": "top-left",
            "coin_position": "top-right",
            "timer_position": "top-center",
            "score_position": "bottom-right",
            "minimap_position": "bottom-left",
        },
        "typography": {
            "font_family": "Press Start 2P, monospace",
            "title_size": 32,
            "subtitle_size": 24,
            "body_size": 16,
            "hud_size": 14,
            "weight_bold": "bold",
            "weight_normal": "normal",
        },
        "asset_prompts": {
            "background": "Vibrant side-scrolling platformer background with parallax layers, bright colors, pixel art style",
            "character": "Cute pixel art hero with a red cap, blue overalls, running pose, 16-bit style",
            "enemy": "Spiky pixel art goomba-like enemy, brown and tan, menacing but cartoonish",
            "coin": "Golden pixel art coin with a dollar sign, spinning animation, shiny highlight",
            "tile": "Pixel art grass and dirt platform tiles, seamless pattern, vibrant green and brown",
        },
    },
    "sci-fi": {
        "palette": {
            "primary": "#00E5FF",
            "secondary": "#7A00FF",
            "accent": "#FF00AA",
            "background": "#0D0D1A",
            "foreground": "#E0E0E0",
            "danger": "#FF3333",
            "success": "#00FF88",
        },
        "hud": {
            "health_position": "bottom-left",
            "coin_position": "top-right",
            "timer_position": "top-center",
            "score_position": "bottom-right",
            "minimap_position": "top-left",
        },
        "typography": {
            "font_family": "Orbitron, sans-serif",
            "title_size": 36,
            "subtitle_size": 28,
            "body_size": 18,
            "hud_size": 16,
            "weight_bold": "700",
            "weight_normal": "400",
        },
        "asset_prompts": {
            "background": "Futuristic neon cityscape with holographic elements, dark purple sky, cyberpunk style",
            "character": "Sleek armored space marine with glowing cyan visor, futuristic rifle, sci-fi concept art",
            "enemy": "Alien drone with red glowing core, metallic body, menacing but sleek",
            "coin": "Glowing energy orb, cyan and magenta swirl, futuristic currency",
            "tile": "Metallic floor panels with neon edge lighting, dark gray and cyan, sci-fi corridor",
        },
    },
    "fantasy": {
        "palette": {
            "primary": "#8B5E3C",
            "secondary": "#3A7D44",
            "accent": "#F4A261",
            "background": "#2B2D42",
            "foreground": "#F8F9FA",
            "danger": "#D62828",
            "success": "#2A9D8F",
        },
        "hud": {
            "health_position": "top-left",
            "coin_position": "top-right",
            "timer_position": "top-center",
            "score_position": "bottom-right",
            "minimap_position": "bottom-left",
        },
        "typography": {
            "font_family": "MedievalSharp, serif",
            "title_size": 34,
            "subtitle_size": 26,
            "body_size": 18,
            "hud_size": 15,
            "weight_bold": "bold",
            "weight_normal": "normal",
        },
        "asset_prompts": {
            "background": "Enchanted forest with ancient ruins, magical glowing mushrooms, fantasy art style",
            "character": "Brave knight with shining armor and a glowing sword, heroic pose, fantasy illustration",
            "enemy": "Goblin with green skin, rusty dagger, sneaky and menacing, fantasy creature",
            "coin": "Ancient gold coin with a dragon emblem, embossed details, fantasy treasure",
            "tile": "Stone brick floor with moss and vines, medieval dungeon, seamless texture",
        },
    },
}


def get_supported_genres() -> List[str]:
    """Return the list of supported game genres."""
    return list(_GENRE_DESIGNS.keys())


def generate_design(genre: str) -> DesignSpec:
    """
    Generate a complete design specification for a given genre.

    Args:
        genre: The game genre (e.g., 'platformer', 'sci-fi', 'fantasy').

    Returns:
        A DesignSpec object containing palette, HUD, typography, and asset prompts.

    Raises:
        ValueError: If the genre is not supported.
    """
    genre_lower = genre.strip().lower()
    if genre_lower not in _GENRE_DESIGNS:
        supported = ", ".join(get_supported_genres())
        raise ValueError(f"Unsupported genre '{genre}'. Supported genres: {supported}")

    data = _GENRE_DESIGNS[genre_lower]
    return DesignSpec(
        genre=genre_lower,
        palette=ColorPalette(**data["palette"]),
        hud=HUDLayout(**data["hud"]),
        typography=Typography(**data["typography"]),
        asset_prompts=AssetPrompt(**data["asset_prompts"]),
    )
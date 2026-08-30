"""
Core design generation logic.
"""

from typing import Dict, List

from .models import AssetPrompt, ColorPalette, DesignSpec, HUDLayout, Typography

# Supported genres and their design parameters.
_GENRE_DESIGNS: Dict[str, Dict] = {
    "snake": {
        "palette": {
            "primary": "#00FF00",
            "secondary": "#008000",
            "accent": "#FFFF00",
            "background": "#000000",
            "text": "#FFFFFF",
        },
        "hud": {
            "score_position": "top-left",
            "health_position": "top-right",
            "font_size": 24,
            "padding": 10,
        },
        "typography": {
            "font_family": "Press Start 2P",
            "fallback_fonts": ["Courier New", "monospace"],
            "base_size": 16,
            "heading_size": 32,
        },
        "asset_prompts": [
            {
                "asset_type": "snake_head",
                "prompt": "Pixel art snake head, green with yellow eyes, facing right, on transparent background",
                "style": "pixel art",
            },
            {
                "asset_type": "food",
                "prompt": "Pixel art apple, red with a small leaf, on transparent background",
                "style": "pixel art",
            },
            {
                "asset_type": "background",
                "prompt": "Dark grid background, subtle green lines, retro arcade feel",
                "style": "pixel art",
            },
        ],
        "metadata": {"theme": "retro arcade", "difficulty": "fast-paced"},
    },
    "arcade": {
        "palette": {
            "primary": "#FF00FF",
            "secondary": "#00FFFF",
            "accent": "#FFFF00",
            "background": "#1A1A2E",
            "text": "#FFFFFF",
        },
        "hud": {
            "score_position": "top-center",
            "health_position": "bottom-left",
            "font_size": 28,
            "padding": 15,
        },
        "typography": {
            "font_family": "Orbitron",
            "fallback_fonts": ["Arial", "sans-serif"],
            "base_size": 18,
            "heading_size": 36,
        },
        "asset_prompts": [
            {
                "asset_type": "snake_head",
                "prompt": "Neon snake head, cyan with magenta stripes, glowing, on dark background",
                "style": "neon vector",
            },
            {
                "asset_type": "food",
                "prompt": "Glowing orb, yellow, energy core, on dark background",
                "style": "neon vector",
            },
            {
                "asset_type": "background",
                "prompt": "Dark space background with neon grid, synthwave style",
                "style": "neon vector",
            },
        ],
        "metadata": {"theme": "neon synthwave", "difficulty": "medium"},
    },
    "retro": {
        "palette": {
            "primary": "#FF6B35",
            "secondary": "#004E89",
            "accent": "#F7C548",
            "background": "#2B2D42",
            "text": "#EDF2F4",
        },
        "hud": {
            "score_position": "top-left",
            "health_position": "top-right",
            "font_size": 20,
            "padding": 8,
        },
        "typography": {
            "font_family": "VT323",
            "fallback_fonts": ["Courier New", "monospace"],
            "base_size": 20,
            "heading_size": 40,
        },
        "asset_prompts": [
            {
                "asset_type": "snake_head",
                "prompt": "8-bit snake head, orange with dark blue outline, retro style",
                "style": "8-bit",
            },
            {
                "asset_type": "food",
                "prompt": "8-bit cherry, red with green stem, retro style",
                "style": "8-bit",
            },
            {
                "asset_type": "background",
                "prompt": "Retro grid background, dark blue with orange lines, CRT effect",
                "style": "8-bit",
            },
        ],
        "metadata": {"theme": "classic 8-bit", "difficulty": "easy"},
    },
}


def list_genres() -> List[str]:
    """Return the list of supported genres."""
    return list(_GENRE_DESIGNS.keys())


def generate_design(genre: str) -> DesignSpec:
    """
    Generate a design specification for the given genre.

    Args:
        genre: The game genre (must be one of the supported genres).

    Returns:
        DesignSpec: The complete design specification.

    Raises:
        ValueError: If the genre is not supported.
    """
    if genre not in _GENRE_DESIGNS:
        raise ValueError(f"Unsupported genre: {genre}. Supported genres: {list_genres()}")

    data = _GENRE_DESIGNS[genre]
    return DesignSpec(
        genre=genre,
        palette=ColorPalette(**data["palette"]),
        hud=HUDLayout(**data["hud"]),
        typography=Typography(**data["typography"]),
        asset_prompts=[AssetPrompt(**ap) for ap in data["asset_prompts"]],
        metadata=data.get("metadata", {}),
    )
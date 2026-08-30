"""
Genre-aware color palette definitions for the game.
"""

from typing import Dict, Any

# Base palette structure
BASE_PALETTE = {
    "background": "#0a0a0f",
    "primary": "#00e5ff",
    "secondary": "#ff00e5",
    "accent": "#ffd700",
    "text": "#ffffff",
    "text_dim": "#aaaaaa",
    "danger": "#ff4444",
    "success": "#44ff44",
    "warning": "#ffaa00",
}

# Genre-specific overrides
GENRE_PALETTES = {
    "cyberpunk": {
        "background": "#0d0d1a",
        "primary": "#00f0ff",
        "secondary": "#ff00aa",
        "accent": "#ffcc00",
        "text": "#e0e0ff",
        "text_dim": "#8888aa",
        "danger": "#ff3366",
        "success": "#00ff88",
        "warning": "#ffaa00",
    },
    "fantasy": {
        "background": "#1a1a2e",
        "primary": "#c9a86a",
        "secondary": "#6a5acd",
        "accent": "#ffd700",
        "text": "#f0e6d2",
        "text_dim": "#a09080",
        "danger": "#b22222",
        "success": "#228b22",
        "warning": "#daa520",
    },
    "sci-fi": {
        "background": "#0a0a0f",
        "primary": "#00bfff",
        "secondary": "#7fffd4",
        "accent": "#ff4500",
        "text": "#f0f8ff",
        "text_dim": "#a9a9a9",
        "danger": "#ff0000",
        "success": "#00ff7f",
        "warning": "#ffa500",
    },
    "post-apocalyptic": {
        "background": "#1a1a1a",
        "primary": "#c0c0c0",
        "secondary": "#8b4513",
        "accent": "#ff6600",
        "text": "#e0e0e0",
        "text_dim": "#808080",
        "danger": "#cc0000",
        "success": "#00cc00",
        "warning": "#ff9900",
    },
}

def get_palette(genre: str = "cyberpunk") -> Dict[str, str]:
    """
    Return the color palette for the given genre.
    Falls back to base palette if genre is unknown.
    """
    genre = genre.lower()
    if genre in GENRE_PALETTES:
        return GENRE_PALETTES[genre]
    return BASE_PALETTE.copy()
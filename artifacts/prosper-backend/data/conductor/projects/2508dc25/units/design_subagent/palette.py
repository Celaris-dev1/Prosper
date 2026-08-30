"""Color palette generation for the design subagent.

Provides genre-aware color palettes for the phaser game.
All palettes are static data; no external dependencies.
"""

from typing import Dict, List

# Known genres supported by the design system
VALID_GENRES = {"space", "fantasy", "cyberpunk", "retro", "minimal"}

# Base palettes per genre. Each palette contains:
#   background, primary, secondary, accent, text, ui_highlight
PALETTES: Dict[str, Dict[str, str]] = {
    "space": {
        "background": "#0b0d17",
        "primary": "#4a90d9",
        "secondary": "#7b61ff",
        "accent": "#ff6b6b",
        "text": "#e0e6ed",
        "ui_highlight": "#f5a623",
    },
    "fantasy": {
        "background": "#1a1a2e",
        "primary": "#e94560",
        "secondary": "#0f3460",
        "accent": "#f5c542",
        "text": "#f0e6d2",
        "ui_highlight": "#8b5e3c",
    },
    "cyberpunk": {
        "background": "#0d0221",
        "primary": "#00f0ff",
        "secondary": "#ff00aa",
        "accent": "#f9f002",
        "text": "#c0c0c0",
        "ui_highlight": "#00ff9f",
    },
    "retro": {
        "background": "#2b2b2b",
        "primary": "#ff6b35",
        "secondary": "#4ecdc4",
        "accent": "#ffe66d",
        "text": "#f7fff7",
        "ui_highlight": "#ff3366",
    },
    "minimal": {
        "background": "#ffffff",
        "primary": "#2d2d2d",
        "secondary": "#6c6c6c",
        "accent": "#0077cc",
        "text": "#1a1a1a",
        "ui_highlight": "#ff9900",
    },
}


def validate_genre(genre: str) -> None:
    """Raise ValueError if genre is not supported."""
    if genre not in VALID_GENRES:
        raise ValueError(
            f"Unsupported genre '{genre}'. Valid genres: {sorted(VALID_GENRES)}"
        )


def get_palette(genre: str) -> Dict[str, str]:
    """Return the color palette for a given genre.

    Args:
        genre: One of the supported genres (see VALID_GENRES).

    Returns:
        A dict with keys: background, primary, secondary, accent, text, ui_highlight.

    Raises:
        ValueError: If genre is not in VALID_GENRES.
    """
    validate_genre(genre)
    return PALETTES[genre].copy()


def list_genres() -> List[str]:
    """Return sorted list of supported genres."""
    return sorted(VALID_GENRES)
"""
Genre-aware color palettes.
"""

SUPPORTED_GENRES = ["fantasy", "sci-fi", "horror", "cyberpunk", "medieval"]

# Each palette contains primary, secondary, accent, background, and text colors.
# Colors are hex strings.
PALETTES = {
    "fantasy": {
        "primary": "#4A90E2",
        "secondary": "#50E3C2",
        "accent": "#F5A623",
        "background": "#1C1C2E",
        "text": "#FFFFFF",
    },
    "sci-fi": {
        "primary": "#00E5FF",
        "secondary": "#76FF03",
        "accent": "#FF4081",
        "background": "#0D0D1A",
        "text": "#E0E0E0",
    },
    "horror": {
        "primary": "#8B0000",
        "secondary": "#2F4F4F",
        "accent": "#FFD700",
        "background": "#0A0A0A",
        "text": "#CCCCCC",
    },
    "cyberpunk": {
        "primary": "#FF00FF",
        "secondary": "#00FFFF",
        "accent": "#FFFF00",
        "background": "#120A1E",
        "text": "#F0F0F0",
    },
    "medieval": {
        "primary": "#8B4513",
        "secondary": "#D2B48C",
        "accent": "#FFD700",
        "background": "#2F1B0E",
        "text": "#F5DEB3",
    },
}


def get_palette(genre: str) -> dict:
    """
    Return the color palette for a given genre.

    Args:
        genre: The genre name (case-insensitive).

    Returns:
        dict with color keys.

    Raises:
        ValueError: If genre is not supported.
    """
    if not isinstance(genre, str) or not genre.strip():
        raise ValueError("Genre must be a non-empty string.")
    normalized = genre.strip().lower()
    if normalized not in SUPPORTED_GENRES:
        raise ValueError(
            f"Unsupported genre '{genre}'. Supported genres: {SUPPORTED_GENRES}"
        )
    return PALETTES[normalized]
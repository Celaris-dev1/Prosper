"""
HUD layout definitions per genre.
"""

SUPPORTED_GENRES = ["fantasy", "sci-fi", "horror", "cyberpunk", "medieval"]

# HUD layout templates: positions are relative (0.0 to 1.0) of screen dimensions.
HUD_LAYOUTS = {
    "fantasy": {
        "health_bar": {"x": 0.02, "y": 0.02, "width": 0.2, "height": 0.03},
        "score": {"x": 0.5, "y": 0.02, "align": "center"},
        "inventory": {"x": 0.02, "y": 0.9, "width": 0.3, "height": 0.08},
        "minimap": {"x": 0.8, "y": 0.02, "width": 0.18, "height": 0.18},
    },
    "sci-fi": {
        "health_bar": {"x": 0.02, "y": 0.02, "width": 0.15, "height": 0.02},
        "score": {"x": 0.5, "y": 0.02, "align": "center"},
        "inventory": {"x": 0.02, "y": 0.92, "width": 0.25, "height": 0.06},
        "minimap": {"x": 0.85, "y": 0.02, "width": 0.13, "height": 0.13},
    },
    "horror": {
        "health_bar": {"x": 0.02, "y": 0.02, "width": 0.25, "height": 0.04},
        "score": {"x": 0.5, "y": 0.02, "align": "center"},
        "inventory": {"x": 0.02, "y": 0.88, "width": 0.35, "height": 0.1},
        "minimap": {"x": 0.75, "y": 0.02, "width": 0.23, "height": 0.23},
    },
    "cyberpunk": {
        "health_bar": {"x": 0.02, "y": 0.02, "width": 0.18, "height": 0.03},
        "score": {"x": 0.5, "y": 0.02, "align": "center"},
        "inventory": {"x": 0.02, "y": 0.9, "width": 0.28, "height": 0.08},
        "minimap": {"x": 0.82, "y": 0.02, "width": 0.16, "height": 0.16},
    },
    "medieval": {
        "health_bar": {"x": 0.02, "y": 0.02, "width": 0.22, "height": 0.035},
        "score": {"x": 0.5, "y": 0.02, "align": "center"},
        "inventory": {"x": 0.02, "y": 0.9, "width": 0.32, "height": 0.09},
        "minimap": {"x": 0.78, "y": 0.02, "width": 0.2, "height": 0.2},
    },
}


def get_hud_layout(genre: str) -> dict:
    """
    Return the HUD layout for a given genre.

    Args:
        genre: The genre name (case-insensitive).

    Returns:
        dict with HUD element positions.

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
    return HUD_LAYOUTS[normalized]
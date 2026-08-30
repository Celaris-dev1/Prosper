"""Typography settings for UI elements."""

from typing import Dict, Any

def get_typography(genre: str) -> Dict[str, Any]:
    """Return typography settings for the given genre."""
    if not isinstance(genre, str) or not genre.strip():
        raise ValueError("Genre must be a non-empty string")

    # Base typography
    base = {
        "font_family": "Arial, sans-serif",
        "title": {"font_size": 32, "font_weight": "bold"},
        "subtitle": {"font_size": 24, "font_weight": "normal"},
        "body": {"font_size": 16, "font_weight": "normal"},
        "button": {"font_size": 18, "font_weight": "bold"},
    }

    genre_fonts = {
        "fantasy": {"font_family": "Georgia, serif", "title": {"font_size": 36, "font_weight": "bold"}},
        "sci-fi": {"font_family": "Courier New, monospace", "body": {"font_size": 14, "font_weight": "normal"}},
        "horror": {"font_family": "Impact, sans-serif", "title": {"font_size": 40, "font_weight": "bold"}},
        "casual": {"font_family": "Comic Sans MS, cursive", "button": {"font_size": 20, "font_weight": "bold"}},
        "retro": {"font_family": "Press Start 2P, cursive", "title": {"font_size": 28, "font_weight": "normal"}},
    }

    typography = base.copy()
    if genre.lower() in genre_fonts:
        genre_style = genre_fonts[genre.lower()]
        typography.update(genre_style)
        # Merge nested dicts
        for key in ["title", "subtitle", "body", "button"]:
            if key in genre_style:
                typography[key].update(genre_style[key])
    return typography
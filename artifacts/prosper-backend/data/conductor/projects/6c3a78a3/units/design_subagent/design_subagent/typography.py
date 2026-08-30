"""
Typography definitions per genre.
"""

SUPPORTED_GENRES = ["fantasy", "sci-fi", "horror", "cyberpunk", "medieval"]

# Typography: font family, base size, heading size, weight, letter spacing.
TYPOGRAPHY = {
    "fantasy": {
        "font_family": "Georgia, serif",
        "base_size": 16,
        "heading_size": 24,
        "weight": "normal",
        "letter_spacing": 0.5,
    },
    "sci-fi": {
        "font_family": "Courier New, monospace",
        "base_size": 14,
        "heading_size": 20,
        "weight": "bold",
        "letter_spacing": 1.0,
    },
    "horror": {
        "font_family": "Impact, sans-serif",
        "base_size": 18,
        "heading_size": 28,
        "weight": "bold",
        "letter_spacing": 0.2,
    },
    "cyberpunk": {
        "font_family": "Arial, sans-serif",
        "base_size": 15,
        "heading_size": 22,
        "weight": "bold",
        "letter_spacing": 0.8,
    },
    "medieval": {
        "font_family": "Times New Roman, serif",
        "base_size": 17,
        "heading_size": 26,
        "weight": "normal",
        "letter_spacing": 0.3,
    },
}


def get_typography(genre: str) -> dict:
    """
    Return typography settings for a given genre.

    Args:
        genre: The genre name (case-insensitive).

    Returns:
        dict with typography keys.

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
    return TYPOGRAPHY[normalized]
"""Genre-aware typography recommendations."""

from typing import Dict, Any

# Font families and size scales per genre.
TYPOGRAPHY: Dict[str, Dict[str, Any]] = {
    "fantasy": {
        "heading_font": "Georgia, serif",
        "body_font": "Verdana, sans-serif",
        "base_size": 16,
        "scale": 1.25,  # modular scale
    },
    "sci-fi": {
        "heading_font": "Orbitron, sans-serif",
        "body_font": "Roboto, sans-serif",
        "base_size": 14,
        "scale": 1.2,
    },
    "horror": {
        "heading_font": "Creepster, cursive",
        "body_font": "Courier New, monospace",
        "base_size": 18,
        "scale": 1.3,
    },
    "cyberpunk": {
        "heading_font": "Press Start 2P, monospace",
        "body_font": "Share Tech Mono, monospace",
        "base_size": 14,
        "scale": 1.15,
    },
    "steampunk": {
        "heading_font": "Cinzel, serif",
        "body_font": "EB Garamond, serif",
        "base_size": 17,
        "scale": 1.22,
    },
    "postapocalyptic": {
        "heading_font": "Special Elite, monospace",
        "body_font": "Raleway, sans-serif",
        "base_size": 16,
        "scale": 1.2,
    },
}

DEFAULT_GENRE = "fantasy"


def get_typography(genre: str) -> Dict[str, Any]:
    """
    Return typography settings for a given genre.

    Args:
        genre: The genre name (case-insensitive).

    Returns:
        A dictionary with font families and size scale.

    Raises:
        ValueError: If the genre is not supported.
    """
    if not isinstance(genre, str):
        raise TypeError("genre must be a string")
    genre_key = genre.strip().lower()
    if genre_key not in TYPOGRAPHY:
        raise ValueError(f"Unsupported genre: {genre}. Supported genres: {', '.join(TYPOGRAPHY.keys())}")
    return TYPOGRAPHY[genre_key].copy()
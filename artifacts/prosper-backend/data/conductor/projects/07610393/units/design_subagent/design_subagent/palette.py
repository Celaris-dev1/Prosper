"""Genre-aware color palette definitions."""

from typing import Dict, Any

# Supported genres and their color palettes.
# Each palette contains hex codes for UI elements.
PALETTES: Dict[str, Dict[str, str]] = {
    "fantasy": {
        "background": "#1a1a2e",
        "primary": "#e94560",
        "secondary": "#0f3460",
        "accent": "#f5c518",
        "text": "#f5f5f5",
        "success": "#4caf50",
        "warning": "#ff9800",
        "danger": "#f44336",
    },
    "sci-fi": {
        "background": "#0d0d0d",
        "primary": "#00e5ff",
        "secondary": "#1a1a2e",
        "accent": "#ff4081",
        "text": "#e0e0e0",
        "success": "#00e676",
        "warning": "#ffea00",
        "danger": "#ff1744",
    },
    "horror": {
        "background": "#0a0a0a",
        "primary": "#8b0000",
        "secondary": "#2f2f2f",
        "accent": "#ff6600",
        "text": "#cccccc",
        "success": "#4caf50",
        "warning": "#ff9800",
        "danger": "#ff0000",
    },
    "cyberpunk": {
        "background": "#0d0221",
        "primary": "#f0f",
        "secondary": "#00ffff",
        "accent": "#ff00ff",
        "text": "#ffffff",
        "success": "#00ff00",
        "warning": "#ffff00",
        "danger": "#ff0000",
    },
    "steampunk": {
        "background": "#3e2723",
        "primary": "#d4a373",
        "secondary": "#5d4037",
        "accent": "#ffb300",
        "text": "#f5f5dc",
        "success": "#8bc34a",
        "warning": "#ff9800",
        "danger": "#d32f2f",
    },
    "postapocalyptic": {
        "background": "#2e2e2e",
        "primary": "#8d6e63",
        "secondary": "#4e342e",
        "accent": "#ff7043",
        "text": "#e0e0e0",
        "success": "#66bb6a",
        "warning": "#ffa726",
        "danger": "#e53935",
    },
}

DEFAULT_GENRE = "fantasy"


def get_palette(genre: str) -> Dict[str, str]:
    """
    Return the color palette for a given genre.

    Args:
        genre: The genre name (case-insensitive).

    Returns:
        A dictionary of color hex codes.

    Raises:
        ValueError: If the genre is not supported.
    """
    if not isinstance(genre, str):
        raise TypeError("genre must be a string")
    genre_key = genre.strip().lower()
    if genre_key not in PALETTES:
        raise ValueError(f"Unsupported genre: {genre}. Supported genres: {', '.join(PALETTES.keys())}")
    return PALETTES[genre_key].copy()
"""Typography definitions for Snake Eater Reborn."""

from dataclasses import dataclass
from typing import Dict, Final

@dataclass(frozen=True)
class Typography:
    """Font and size settings for the game UI."""
    font_family: str
    title_size: int
    body_size: int
    hud_size: int

_TYPOGRAPHIES: Final[Dict[str, Typography]] = {
    "desert": Typography(
        font_family="Arial, sans-serif",
        title_size=48,
        body_size=24,
        hud_size=18,
    ),
    "forest": Typography(
        font_family="Georgia, serif",
        title_size=48,
        body_size=24,
        hud_size=18,
    ),
    "cyberpunk": Typography(
        font_family="Courier New, monospace",
        title_size=56,
        body_size=28,
        hud_size=20,
    ),
    "ocean": Typography(
        font_family="Verdana, sans-serif",
        title_size=48,
        body_size=24,
        hud_size=18,
    ),
}

_DEFAULT_GENRE: Final[str] = "desert"

def get_typography(genre: str) -> Typography:
    """
    Return the typography settings for the given genre.

    Args:
        genre: The game genre (case-insensitive).

    Returns:
        A Typography instance.

    Raises:
        ValueError: If genre is not a non-empty string.
    """
    if not isinstance(genre, str) or not genre.strip():
        raise ValueError("genre must be a non-empty string")
    normalized = genre.strip().lower()
    return _TYPOGRAPHIES.get(normalized, _TYPOGRAPHIES[_DEFAULT_GENRE])
"""Genre-aware color palette definitions for Snake Eater Reborn."""

from dataclasses import dataclass
from typing import Dict, Final

@dataclass(frozen=True)
class Palette:
    """Color palette for a game genre."""
    background: str
    primary: str
    secondary: str
    accent: str
    text: str
    danger: str

# Predefined palettes for supported genres.
_PALETTES: Final[Dict[str, Palette]] = {
    "desert": Palette(
        background="#1a1a2e",
        primary="#e94560",
        secondary="#f5a623",
        accent="#0f3460",
        text="#ffffff",
        danger="#ff0000",
    ),
    "forest": Palette(
        background="#0b3d0b",
        primary="#4caf50",
        secondary="#8bc34a",
        accent="#2e7d32",
        text="#ffffff",
        danger="#ff5722",
    ),
    "cyberpunk": Palette(
        background="#0d0221",
        primary="#00f0ff",
        secondary="#ff00ff",
        accent="#7b2ff7",
        text="#ffffff",
        danger="#ff0040",
    ),
    "ocean": Palette(
        background="#001f3f",
        primary="#0074d9",
        secondary="#7fdbff",
        accent="#39cccc",
        text="#ffffff",
        danger="#ff4136",
    ),
}

_DEFAULT_GENRE: Final[str] = "desert"

def generate_palette(genre: str) -> Palette:
    """
    Return the color palette for the given genre.

    Args:
        genre: The game genre (case-insensitive).

    Returns:
        A Palette instance.

    Raises:
        ValueError: If genre is not a non-empty string.
    """
    if not isinstance(genre, str) or not genre.strip():
        raise ValueError("genre must be a non-empty string")
    normalized = genre.strip().lower()
    return _PALETTES.get(normalized, _PALETTES[_DEFAULT_GENRE])
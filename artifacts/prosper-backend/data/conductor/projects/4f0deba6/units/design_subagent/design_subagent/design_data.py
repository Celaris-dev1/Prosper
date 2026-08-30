"""
Genre-aware color palettes and typography definitions.
"""

from dataclasses import dataclass, field
from typing import Dict

# Supported genres
SUPPORTED_GENRES = {"platformer", "rpg", "puzzle", "shooter"}


@dataclass(frozen=True)
class Palette:
    """Color palette for a game genre."""
    background: str
    foreground: str
    primary: str
    secondary: str
    accent: str
    danger: str
    success: str


@dataclass(frozen=True)
class Typography:
    """Typography settings for a game genre."""
    font_family: str
    sizes: Dict[str, int] = field(default_factory=dict)
    weights: Dict[str, str] = field(default_factory=dict)


# Default palettes per genre
_PALETTES = {
    "platformer": Palette(
        background="#1a1a2e",
        foreground="#e0e0e0",
        primary="#e94560",
        secondary="#0f3460",
        accent="#f5c518",
        danger="#ff4d4d",
        success="#4caf50",
    ),
    "rpg": Palette(
        background="#2d1b4e",
        foreground="#f0e6d2",
        primary="#c9a227",
        secondary="#3b2f63",
        accent="#7b2d8b",
        danger="#b22222",
        success="#228b22",
    ),
    "puzzle": Palette(
        background="#1e3a5f",
        foreground="#ffffff",
        primary="#ff6f61",
        secondary="#2c3e50",
        accent="#f7dc6f",
        danger="#e74c3c",
        success="#2ecc71",
    ),
    "shooter": Palette(
        background="#0b0b0b",
        foreground="#c0c0c0",
        primary="#ff6600",
        secondary="#333333",
        accent="#00ffff",
        danger="#ff0000",
        success="#00ff00",
    ),
}

# Default typography per genre
_TYPOGRAPHIES = {
    "platformer": Typography(
        font_family="'Press Start 2P', monospace",
        sizes={"hud": 16, "title": 32, "body": 14},
        weights={"normal": "400", "bold": "700"},
    ),
    "rpg": Typography(
        font_family="'Cinzel', serif",
        sizes={"hud": 18, "title": 40, "body": 16},
        weights={"normal": "400", "bold": "700"},
    ),
    "puzzle": Typography(
        font_family="'Nunito', sans-serif",
        sizes={"hud": 20, "title": 36, "body": 16},
        weights={"normal": "400", "bold": "800"},
    ),
    "shooter": Typography(
        font_family="'Orbitron', sans-serif",
        sizes={"hud": 14, "title": 28, "body": 12},
        weights={"normal": "400", "bold": "900"},
    ),
}


def _validate_genre(genre: str) -> str:
    """Validate genre and return normalized lowercase value."""
    genre = genre.lower().strip()
    if genre not in SUPPORTED_GENRES:
        raise ValueError(f"Unsupported genre '{genre}'. Supported: {sorted(SUPPORTED_GENRES)}")
    return genre


def get_palette(genre: str) -> Palette:
    """Return the palette for the given genre."""
    return _PALETTES[_validate_genre(genre)]


def get_typography(genre: str) -> Typography:
    """Return the typography for the given genre."""
    return _TYPOGRAPHIES[_validate_genre(genre)]
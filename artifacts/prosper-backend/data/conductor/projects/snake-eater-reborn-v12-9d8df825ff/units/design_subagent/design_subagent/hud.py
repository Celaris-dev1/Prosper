"""HUD layout definitions for Snake Eater Reborn."""

from dataclasses import dataclass
from typing import Dict, Final, Tuple

@dataclass(frozen=True)
class HUDLayout:
    """Screen positions for HUD elements."""
    score: Tuple[int, int]
    lives: Tuple[int, int]
    level: Tuple[int, int]
    message: Tuple[int, int]

_LAYOUTS: Final[Dict[str, HUDLayout]] = {
    "desert": HUDLayout(
        score=(20, 20),
        lives=(20, 50),
        level=(20, 80),
        message=(400, 300),
    ),
    "forest": HUDLayout(
        score=(20, 20),
        lives=(20, 50),
        level=(20, 80),
        message=(400, 300),
    ),
    "cyberpunk": HUDLayout(
        score=(20, 20),
        lives=(20, 50),
        level=(20, 80),
        message=(400, 300),
    ),
    "ocean": HUDLayout(
        score=(20, 20),
        lives=(20, 50),
        level=(20, 80),
        message=(400, 300),
    ),
}

_DEFAULT_GENRE: Final[str] = "desert"

def get_hud_layout(genre: str) -> HUDLayout:
    """
    Return the HUD layout for the given genre.

    Args:
        genre: The game genre (case-insensitive).

    Returns:
        A HUDLayout instance.

    Raises:
        ValueError: If genre is not a non-empty string.
    """
    if not isinstance(genre, str) or not genre.strip():
        raise ValueError("genre must be a non-empty string")
    normalized = genre.strip().lower()
    return _LAYOUTS.get(normalized, _LAYOUTS[_DEFAULT_GENRE])
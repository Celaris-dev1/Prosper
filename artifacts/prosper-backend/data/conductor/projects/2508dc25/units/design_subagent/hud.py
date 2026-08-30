"""HUD layout definitions for the design subagent.

Provides genre-aware HUD layout specifications for the phaser game.
"""

from dataclasses import dataclass
from typing import Dict

from palette import validate_genre


@dataclass(frozen=True)
class HUDLayout:
    """Immutable HUD layout specification.

    All positions are in normalized coordinates (0.0 to 1.0) relative to
    screen width/height. Sizes are in pixels (assuming 1920x1080 base).
    """

    score_position: tuple  # (x, y) normalized
    lives_position: tuple
    timer_position: tuple
    score_font_size: int
    lives_font_size: int
    timer_font_size: int
    padding: int


# Layouts per genre. Positions are normalized (0-1).
HUD_LAYOUTS: Dict[str, HUDLayout] = {
    "space": HUDLayout(
        score_position=(0.02, 0.02),
        lives_position=(0.98, 0.02),
        timer_position=(0.5, 0.02),
        score_font_size=28,
        lives_font_size=24,
        timer_font_size=24,
        padding=10,
    ),
    "fantasy": HUDLayout(
        score_position=(0.02, 0.02),
        lives_position=(0.98, 0.02),
        timer_position=(0.5, 0.02),
        score_font_size=32,
        lives_font_size=28,
        timer_font_size=28,
        padding=12,
    ),
    "cyberpunk": HUDLayout(
        score_position=(0.02, 0.02),
        lives_position=(0.98, 0.02),
        timer_position=(0.5, 0.02),
        score_font_size=30,
        lives_font_size=26,
        timer_font_size=26,
        padding=8,
    ),
    "retro": HUDLayout(
        score_position=(0.02, 0.02),
        lives_position=(0.98, 0.02),
        timer_position=(0.5, 0.02),
        score_font_size=26,
        lives_font_size=22,
        timer_font_size=22,
        padding=6,
    ),
    "minimal": HUDLayout(
        score_position=(0.02, 0.02),
        lives_position=(0.98, 0.02),
        timer_position=(0.5, 0.02),
        score_font_size=24,
        lives_font_size=20,
        timer_font_size=20,
        padding=5,
    ),
}


def get_hud_layout(genre: str) -> HUDLayout:
    """Return the HUD layout for a given genre.

    Args:
        genre: One of the supported genres.

    Returns:
        HUDLayout instance.

    Raises:
        ValueError: If genre is not supported.
    """
    validate_genre(genre)
    return HUD_LAYOUTS[genre]
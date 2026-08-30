"""
HUD layout definitions for the game.
"""

from dataclasses import dataclass
from typing import Tuple


@dataclass(frozen=True)
class HudLayout:
    """Screen positions and sizes for HUD elements."""
    score_position: Tuple[int, int]
    health_position: Tuple[int, int]
    coin_position: Tuple[int, int]
    timer_position: Tuple[int, int]
    font_size: int
    padding: int


# Default HUD layouts per genre (screen assumed 800x600)
_HUD_LAYOUTS = {
    "platformer": HudLayout(
        score_position=(20, 20),
        health_position=(20, 50),
        coin_position=(20, 80),
        timer_position=(760, 20),
        font_size=16,
        padding=10,
    ),
    "rpg": HudLayout(
        score_position=(20, 20),
        health_position=(20, 60),
        coin_position=(20, 100),
        timer_position=(740, 20),
        font_size=18,
        padding=12,
    ),
    "puzzle": HudLayout(
        score_position=(20, 20),
        health_position=(20, 60),
        coin_position=(20, 100),
        timer_position=(740, 20),
        font_size=20,
        padding=12,
    ),
    "shooter": HudLayout(
        score_position=(20, 20),
        health_position=(20, 50),
        coin_position=(20, 80),
        timer_position=(760, 20),
        font_size=14,
        padding=8,
    ),
}


def get_hud_layout(genre: str) -> HudLayout:
    """Return the HUD layout for the given genre."""
    from .design_data import _validate_genre
    return _HUD_LAYOUTS[_validate_genre(genre)]
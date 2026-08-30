"""
Design Subagent - provides genre-aware design tokens for the game.
"""

from .palette import get_palette
from .typography import get_typography
from .hud_layout import get_hud_layout

class DesignSystem:
    """
    Aggregates all design tokens for a given genre.
    """

    def __init__(self, genre: str = "cyberpunk", screen_width: int = 1920, screen_height: int = 1080):
        self.genre = genre
        self.screen_width = screen_width
        self.screen_height = screen_height
        self.palette = get_palette(genre)
        self.typography = get_typography(genre)
        self.hud_layout = get_hud_layout(screen_width, screen_height)

    def to_dict(self) -> dict:
        """Return the full design system as a dictionary."""
        return {
            "genre": self.genre,
            "palette": self.palette,
            "typography": self.typography,
            "hud_layout": self.hud_layout,
        }

__all__ = ["DesignSystem", "get_palette", "get_typography", "get_hud_layout"]
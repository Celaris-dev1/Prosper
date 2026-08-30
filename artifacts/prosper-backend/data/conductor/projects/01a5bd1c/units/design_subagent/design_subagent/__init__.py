"""
Design Subagent service.

Provides genre-aware design guidance: color palettes, HUD layout, typography,
and asset prompts. This package is consumed by downstream systems.
"""

from .palette import PaletteGenerator, GenrePalette
from .hud import HUDLayout, HUDComponent
from .typography import Typography, FontSpec

__all__ = [
    "PaletteGenerator",
    "GenrePalette",
    "HUDLayout",
    "HUDComponent",
    "Typography",
    "FontSpec",
    "DesignSubagent",
]


class DesignSubagent:
    """
    High-level facade for design generation.
    """

    def __init__(self, genre: str = "fantasy"):
        self.genre = genre
        self.palette_gen = PaletteGenerator(genre)
        self.hud_layout = HUDLayout(genre)
        self.typography = Typography(genre)

    def get_full_design(self) -> dict:
        """Return a complete design spec for the current genre."""
        return {
            "genre": self.genre,
            "palette": self.palette_gen.generate(),
            "hud": self.hud_layout.generate(),
            "typography": self.typography.generate(),
        }
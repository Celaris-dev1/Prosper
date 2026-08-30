from .palette import ColorPalette, PaletteGenerator
from .hud import HUDLayout, HUDLayoutGenerator, HUDElement
from .typography import Typography, TypographyGenerator

class DesignSubagent:
    """Service that provides design assets for the game."""

    def __init__(self, genre: str = "storm_riders"):
        self.genre = genre
        self.palette = PaletteGenerator.generate(genre)
        self.typography = TypographyGenerator.generate(genre)

    def get_palette(self) -> ColorPalette:
        return self.palette

    def get_typography(self) -> Typography:
        return self.typography

    def get_hud_layout(self, resolution=(1920, 1080)) -> HUDLayout:
        return HUDLayoutGenerator.generate(resolution)

    def generate_asset_prompt(self, asset_type: str, description: str) -> str:
        """Generate a prompt for an asset based on the design system."""
        palette = self.palette
        typography = self.typography
        prompt = (
            f"Create a {asset_type} for Storm Riders, a 3D isometric action RPG. "
            f"Style: {self.genre}. "
            f"Primary color: {palette.primary}, secondary: {palette.secondary}, "
            f"accent: {palette.accent}, background: {palette.background}. "
            f"Typography: {typography.font_family}. "
            f"Description: {description}"
        )
        return prompt

# Convenience function
def create_design_subagent(genre: str = "storm_riders") -> DesignSubagent:
    return DesignSubagent(genre)

__all__ = [
    "ColorPalette",
    "PaletteGenerator",
    "HUDLayout",
    "HUDLayoutGenerator",
    "HUDElement",
    "Typography",
    "TypographyGenerator",
    "DesignSubagent",
    "create_design_subagent"
]
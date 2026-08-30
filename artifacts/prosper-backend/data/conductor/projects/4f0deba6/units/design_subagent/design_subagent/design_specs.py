"""
Design specifications for a platformer game.
Provides genre-aware color palette, HUD layout, typography, and asset prompts.
"""

from dataclasses import dataclass
from typing import Dict, Any

@dataclass
class ColorPalette:
    background: str
    platform: str
    player: str
    coin: str
    obstacle: str
    ui_text: str
    ui_background: str

@dataclass
class HudLayout:
    score_position: tuple
    lives_position: tuple
    timer_position: tuple
    font_size: int

@dataclass
class Typography:
    font_family: str
    title_size: int
    hud_size: int
    message_size: int

@dataclass
class AssetPrompts:
    player: str
    coin: str
    platform: str
    obstacle: str
    background: str

class DesignSubagent:
    """Provides design specifications for the platformer game."""

    def __init__(self, genre: str = "platformer"):
        self.genre = genre.lower()
        if self.genre != "platformer":
            raise ValueError(f"Unsupported genre: {genre}. Only 'platformer' is supported.")

    def get_color_palette(self) -> ColorPalette:
        """Return the color palette for the platformer genre."""
        return ColorPalette(
            background="#87CEEB",  # sky blue
            platform="#8B4513",    # saddle brown
            player="#FF4500",      # orange red
            coin="#FFD700",        # gold
            obstacle="#FF0000",    # red
            ui_text="#FFFFFF",     # white
            ui_background="#000000" # black
        )

    def get_hud_layout(self) -> HudLayout:
        """Return HUD layout positions and sizes."""
        return HudLayout(
            score_position=(10, 10),
            lives_position=(10, 50),
            timer_position=(10, 90),
            font_size=20
        )

    def get_typography(self) -> Typography:
        """Return typography settings."""
        return Typography(
            font_family="Arial, sans-serif",
            title_size=48,
            hud_size=20,
            message_size=24
        )

    def get_asset_prompts(self) -> AssetPrompts:
        """Return prompts for generating game assets."""
        return AssetPrompts(
            player="A small cartoon character with a red shirt and blue pants, running pose, 32x32 pixels, transparent background",
            coin="A golden circle with a dollar sign, shiny, 16x16 pixels, transparent background",
            platform="A brown rectangular platform with grass on top, 64x16 pixels, tileable",
            obstacle="A red spiked ball, dangerous, 24x24 pixels, transparent background",
            background="A sunny sky with clouds and distant hills, 800x600 pixels, parallax layers"
        )

    def get_all_specs(self) -> Dict[str, Any]:
        """Return all design specifications as a dictionary."""
        return {
            "color_palette": self.get_color_palette(),
            "hud_layout": self.get_hud_layout(),
            "typography": self.get_typography(),
            "asset_prompts": self.get_asset_prompts()
        }
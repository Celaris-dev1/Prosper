"""
Design Subagent for Coop Arena Shooter.

Provides genre-aware design specifications: color palette, HUD layout,
typography, and asset prompts. Consumed by downstream systems.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field, asdict
from typing import Dict, List, Optional, Union

# -----------------------------------------------------------------------------
# Data structures
# -----------------------------------------------------------------------------

@dataclass(frozen=True)
class ColorPalette:
    """Color palette definition."""
    primary: str
    secondary: str
    accent: str
    background: str
    text_light: str
    text_dark: str
    danger: str
    success: str

    def validate(self) -> None:
        """Validate that all colors are hex strings."""
        for name, value in self.__dict__.items():
            if not isinstance(value, str) or not value.startswith("#") or len(value) != 7:
                raise ValueError(f"Invalid hex color for {name}: {value}")


@dataclass(frozen=True)
class HUDLayout:
    """HUD layout specification."""
    health_bar_position: tuple[float, float]  # (x, y) as fraction of screen
    ammo_counter_position: tuple[float, float]
    score_position: tuple[float, float]
    minimap_position: tuple[float, float]
    inventory_slots: int = 4
    font_scale: float = 1.0

    def validate(self) -> None:
        """Validate positions are in [0,1] and inventory_slots positive."""
        for pos_name, pos in [("health_bar", self.health_bar_position),
                              ("ammo_counter", self.ammo_counter_position),
                              ("score", self.score_position),
                              ("minimap", self.minimap_position)]:
            if not (0.0 <= pos[0] <= 1.0 and 0.0 <= pos[1] <= 1.0):
                raise ValueError(f"{pos_name} position out of bounds: {pos}")
        if self.inventory_slots <= 0:
            raise ValueError("inventory_slots must be positive")


@dataclass(frozen=True)
class Typography:
    """Typography specification."""
    font_family: str
    title_size: int
    header_size: int
    body_size: int
    small_size: int

    def validate(self) -> None:
        """Validate font sizes are positive integers."""
        for size_name, size in [("title", self.title_size),
                                ("header", self.header_size),
                                ("body", self.body_size),
                                ("small", self.small_size)]:
            if not isinstance(size, int) or size <= 0:
                raise ValueError(f"{size_name} size must be a positive integer")


@dataclass(frozen=True)
class AssetPrompts:
    """Asset generation prompts."""
    character_sheet: str
    enemy_sheet: str
    weapon_icons: str
    environment_tiles: str
    ui_elements: str

    def validate(self) -> None:
        """Ensure prompts are non-empty strings."""
        for field_name, prompt in self.__dict__.items():
            if not isinstance(prompt, str) or not prompt.strip():
                raise ValueError(f"{field_name} prompt must be a non-empty string")


@dataclass(frozen=True)
class DesignConfig:
    """Complete design specification."""
    palette: ColorPalette
    hud: HUDLayout
    typography: Typography
    asset_prompts: AssetPrompts

    def to_dict(self) -> Dict[str, Union[Dict, str, int, tuple]]:
        """Convert to JSON‑serializable dict."""
        return asdict(self)

    def to_json(self) -> str:
        """Serialize to JSON string."""
        return json.dumps(self.to_dict(), indent=2)


# -----------------------------------------------------------------------------
# Service implementation
# -----------------------------------------------------------------------------

class DesignSubagent:
    """
    Generates design specifications for the Coop Arena Shooter.
    All methods are deterministic and safe to call multiple times.
    """

    # Default palette for a futuristic arena shooter
    DEFAULT_PALETTE = ColorPalette(
        primary="#00E5FF",    # cyan
        secondary="#FF4081",  # pink
        accent="#FFD740",     # amber
        background="#0E0E10", # near black
        text_light="#FFFFFF",
        text_dark="#1A1A1A",
        danger="#FF1744",
        success="#00E676"
    )

    # Default HUD layout (fractions of screen)
    DEFAULT_HUD = HUDLayout(
        health_bar_position=(0.05, 0.05),
        ammo_counter_position=(0.05, 0.15),
        score_position=(0.95, 0.05),
        minimap_position=(0.95, 0.85),
        inventory_slots=4,
        font_scale=1.0
    )

    # Default typography
    DEFAULT_TYPOGRAPHY = Typography(
        font_family="Orbitron, sans-serif",
        title_size=48,
        header_size=32,
        body_size=18,
        small_size=12
    )

    def __init__(self, genre: str = "coop_arena_shooter") -> None:
        """
        Initialize the subagent.

        Args:
            genre: Game genre identifier. Currently only 'coop_arena_shooter'
                   is supported.

        Raises:
            ValueError: If genre is not supported.
        """
        if genre != "coop_arena_shooter":
            raise ValueError(f"Unsupported genre: {genre}")
        self.genre = genre
        self._palette = self.DEFAULT_PALETTE
        self._hud = self.DEFAULT_HUD
        self._typography = self.DEFAULT_TYPOGRAPHY
        self._asset_prompts = self._generate_asset_prompts()

    # -------------------------------------------------------------------------
    # Public API
    # -------------------------------------------------------------------------

    def get_palette(self) -> ColorPalette:
        """Return the current color palette."""
        return self._palette

    def get_hud(self) -> HUDLayout:
        """Return the current HUD layout."""
        return self._hud

    def get_typography(self) -> Typography:
        """Return the current typography."""
        return self._typography

    def get_asset_prompts(self) -> AssetPrompts:
        """Return the current asset prompts."""
        return self._asset_prompts

    def generate_config(self) -> DesignConfig:
        """
        Generate a complete design configuration.

        Returns:
            DesignConfig object with all design elements.
        """
        return DesignConfig(
            palette=self._palette,
            hud=self._hud,
            typography=self._typography,
            asset_prompts=self._asset_prompts
        )

    def generate_json(self) -> str:
        """Generate a JSON string of the full design configuration."""
        return self.generate_config().to_json()

    # -------------------------------------------------------------------------
    # Internal helpers
    # -------------------------------------------------------------------------

    def _generate_asset_prompts(self) -> AssetPrompts:
        """
        Build asset generation prompts tailored to the genre.
        """
        return AssetPrompts(
            character_sheet=(
                "Top-down 2D character sprite sheet for a futuristic soldier, "
                "4 directions, 8 frames each, cyberpunk style, neon accents, "
                "clean outlines, transparent background."
            ),
            enemy_sheet=(
                "Top-down 2D enemy sprite sheet for alien creatures, "
                "3 variants, 4 directions, 8 frames each, dark bio-mechanical "
                "design, with glowing weak points, transparent background."
            ),
            weapon_icons=(
                "Set of 16x16 pixel art weapon icons: assault rifle, shotgun, "
                "sniper, pistol, rocket launcher, energy blaster, and melee "
                "weapon. Consistent style with neon glow, dark background."
            ),
            environment_tiles=(
                "64x64 tileset for sci-fi arena environment: metal floors, "
                "crates, barriers, walls, and decorative elements. Seamless, "
                "with ambient occlusion and neon edge lighting."
            ),
            ui_elements=(
                "HUD elements: health bar, ammo counter, score panel, minimap "
                "frame, inventory slots. Flat design with neon borders and "
                "semi-transparent dark background."
            )
        )

    def __repr__(self) -> str:
        return f"DesignSubagent(genre={self.genre!r})"


# -----------------------------------------------------------------------------
# Usage example
# -----------------------------------------------------------------------------
if __name__ == "__main__":
    agent = DesignSubagent()
    print(agent.generate_json())
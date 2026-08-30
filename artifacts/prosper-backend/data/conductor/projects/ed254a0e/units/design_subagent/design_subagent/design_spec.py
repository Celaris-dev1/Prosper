"""
Design Subagent - Core design specification generator for Flappy Orbit v3.
Provides genre-aware color palettes, HUD layout, typography, and asset prompts.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional
import re

# ---------------------------------------------------------------------------
# Data structures
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class ColorPalette:
    """Color palette for the game."""
    primary: str
    secondary: str
    accent: str
    background: str
    text: str
    danger: str
    success: str

    def __post_init__(self):
        hex_pattern = re.compile(r'^#[0-9A-Fa-f]{6}$')
        for color_name, color_value in self.__dict__.items():
            if not hex_pattern.match(color_value):
                raise ValueError(f"Invalid hex color for {color_name}: {color_value}")


@dataclass(frozen=True)
class Typography:
    """Typography choices for the game."""
    heading_font: str
    body_font: str
    ui_font: str
    heading_size: int
    body_size: int
    ui_size: int


@dataclass(frozen=True)
class HUDLayout:
    """HUD element positions and sizes (in pixels, relative to 1920x1080)."""
    score: Dict[str, int]
    lives: Dict[str, int]
    high_score: Dict[str, int]
    pause_button: Dict[str, int]

    def __post_init__(self):
        # Validate that all positions are within a 1920x1080 screen
        for element_name, rect in self.__dict__.items():
            if not isinstance(rect, dict):
                raise TypeError(f"{element_name} must be a dict")
            required_keys = {"x", "y", "width", "height"}
            if not required_keys.issubset(rect.keys()):
                raise ValueError(f"{element_name} missing keys: {required_keys - rect.keys()}")
            if rect["x"] < 0 or rect["y"] < 0:
                raise ValueError(f"{element_name} coordinates must be non-negative")
            if rect["x"] + rect["width"] > 1920 or rect["y"] + rect["height"] > 1080:
                raise ValueError(f"{element_name} extends beyond screen bounds")


@dataclass(frozen=True)
class AssetPrompts:
    """Prompts for generating game assets via AI or manual creation."""
    satellite: str
    asteroid: str
    background: str
    explosion: str
    powerup: str


@dataclass(frozen=True)
class DesignSpec:
    """Complete design specification for the game."""
    genre: str
    palette: ColorPalette
    typography: Typography
    hud_layout: HUDLayout
    asset_prompts: AssetPrompts


# ---------------------------------------------------------------------------
# Genre-specific design definitions
# ---------------------------------------------------------------------------

# Space arcade palette (default)
SPACE_ARCADE_PALETTE = ColorPalette(
    primary="#00BFFF",      # Deep Sky Blue
    secondary="#FFD700",    # Gold
    accent="#FF4500",       # Orange Red
    background="#0B0C10",   # Near black
    text="#FFFFFF",         # White
    danger="#FF0000",       # Red
    success="#32CD32"       # Lime Green
)

SPACE_ARCADE_TYPOGRAPHY = Typography(
    heading_font="Orbitron",
    body_font="Roboto",
    ui_font="Exo 2",
    heading_size=48,
    body_size=24,
    ui_size=18
)

SPACE_ARCADE_HUD = HUDLayout(
    score={"x": 20, "y": 20, "width": 200, "height": 50},
    lives={"x": 20, "y": 80, "width": 200, "height": 50},
    high_score={"x": 1700, "y": 20, "width": 200, "height": 50},
    pause_button={"x": 1850, "y": 20, "width": 50, "height": 50}
)

SPACE_ARCADE_ASSETS = AssetPrompts(
    satellite="A sleek, futuristic satellite with solar panels, side view, vector art, bright colors, transparent background",
    asteroid="A rugged, irregularly shaped asteroid with craters, dark gray with subtle highlights, vector art, transparent background",
    background="A deep space background with stars, nebulas, and distant planets, dark blue and purple tones, parallax layers",
    explosion="A bright orange and yellow explosion effect, radial burst, semi-transparent, vector art",
    powerup="A glowing green power-up icon, star shape, with a shine effect, vector art"
)

# Additional genres can be added here
GENRE_DESIGNS = {
    "space_arcade": DesignSpec(
        genre="space_arcade",
        palette=SPACE_ARCADE_PALETTE,
        typography=SPACE_ARCADE_TYPOGRAPHY,
        hud_layout=SPACE_ARCADE_HUD,
        asset_prompts=SPACE_ARCADE_ASSETS
    )
}


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def generate_design_spec(genre: str = "space_arcade") -> DesignSpec:
    """
    Generate a design specification for the given genre.

    Args:
        genre: The game genre. Currently supports "space_arcade".

    Returns:
        DesignSpec: A complete design specification.

    Raises:
        ValueError: If the genre is not supported.
    """
    if not isinstance(genre, str) or not genre.strip():
        raise ValueError("Genre must be a non-empty string")
    genre = genre.strip().lower()
    if genre not in GENRE_DESIGNS:
        raise ValueError(f"Unsupported genre: {genre}. Supported genres: {list(GENRE_DESIGNS.keys())}")
    return GENRE_DESIGNS[genre]


def validate_design_spec(spec: DesignSpec) -> bool:
    """
    Validate that a DesignSpec instance is well-formed.

    Args:
        spec: The DesignSpec to validate.

    Returns:
        bool: True if valid, raises otherwise.
    """
    if not isinstance(spec, DesignSpec):
        raise TypeError("spec must be a DesignSpec instance")
    # Dataclass __post_init__ already validates palette and HUD layout
    # Additional checks:
    if not spec.genre or not isinstance(spec.genre, str):
        raise ValueError("Genre must be a non-empty string")
    if not spec.asset_prompts.satellite or not spec.asset_prompts.asteroid:
        raise ValueError("Asset prompts must be non-empty")
    return True
"""Service functions for generating design configurations."""

from typing import Dict, List
from .models import (
    ColorPalette,
    HUDLayout,
    Typography,
    AssetPrompt,
    DesignConfig,
)

# Default design for desert snake game
_DESERT_PALETTE = ColorPalette(
    primary="#D4A373",
    secondary="#FAEDCD",
    accent="#CCD5AE",
    background="#FEFAE0",
    text="#3A2E39",
    ui_border="#8A5A44",
)

_DESERT_HUD = HUDLayout(
    score_position="top-left",
    score_font_size=24,
    lives_position="top-right",
    lives_font_size=24,
    message_position="center",
    message_font_size=32,
    hud_opacity=0.8,
)

_DESERT_TYPOGRAPHY = Typography(
    font_family="Courier New",
    title_size=48,
    body_size=16,
    button_size=20,
    letter_spacing=1.5,
)

_DESERT_ASSET_PROMPTS = [
    AssetPrompt(
        asset_type="snake",
        prompt="A stylized desert snake with geometric patterns, vibrant colors, side view",
        style="flat vector art",
    ),
    AssetPrompt(
        asset_type="food",
        prompt="A glowing cactus fruit or desert berry, pixel art style",
        style="pixel art",
    ),
    AssetPrompt(
        asset_type="background",
        prompt="A desert landscape with dunes, cacti, and a clear sky, warm colors",
        style="low-poly 3D",
    ),
    AssetPrompt(
        asset_type="wall",
        prompt="A sandstone brick wall texture, seamless pattern",
        style="tileable texture",
    ),
]

# Mapping of genres to design configs (extensible)
_DESIGN_REGISTRY: Dict[str, DesignConfig] = {
    "desert": DesignConfig(
        genre="desert",
        palette=_DESERT_PALETTE,
        hud=_DESERT_HUD,
        typography=_DESERT_TYPOGRAPHY,
        asset_prompts=_DESERT_ASSET_PROMPTS,
    )
}

# Default fallback if genre not found
_DEFAULT_GENRE = "desert"


def get_color_palette(genre: str = _DEFAULT_GENRE) -> ColorPalette:
    """Return color palette for a genre."""
    return get_design_config(genre).palette


def get_hud_layout(genre: str = _DEFAULT_GENRE) -> HUDLayout:
    """Return HUD layout for a genre."""
    return get_design_config(genre).hud


def get_typography(genre: str = _DEFAULT_GENRE) -> Typography:
    """Return typography for a genre."""
    return get_design_config(genre).typography


def get_asset_prompts(genre: str = _DEFAULT_GENRE) -> List[AssetPrompt]:
    """Return asset prompts for a genre."""
    return get_design_config(genre).asset_prompts


def get_design_config(genre: str = _DEFAULT_GENRE) -> DesignConfig:
    """Return full design config for a genre.

    Falls back to the default genre if the requested genre is not registered.
    """
    normalized = genre.strip().lower()
    if normalized not in _DESIGN_REGISTRY:
        normalized = _DEFAULT_GENRE
    return _DESIGN_REGISTRY[normalized]
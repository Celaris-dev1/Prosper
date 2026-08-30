"""Design subagent public API.

Provides genre-aware color palettes, HUD layouts, typography, and asset
prompts for the Snake Eater Arcade Deluxe R2 game.
"""

from .models import (
    AssetPrompt,
    ColorPalette,
    DesignSpec,
    HudLayout,
    Typography,
)
from .services import (
    SUPPORTED_GENRES,
    build_design_spec,
    get_asset_prompts,
    get_hud_layout,
    get_palette,
    get_typography,
    list_genres,
    validate_genre,
)

__all__ = [
    "AssetPrompt",
    "ColorPalette",
    "DesignSpec",
    "HudLayout",
    "Typography",
    "SUPPORTED_GENRES",
    "build_design_spec",
    "get_asset_prompts",
    "get_hud_layout",
    "get_palette",
    "get_typography",
    "list_genres",
    "validate_genre",
]
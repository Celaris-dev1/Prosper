"""Design Subagent package.

Provides genre-aware color palettes, HUD layouts, typography, and asset prompts.
"""

from .models import (
    ColorPalette,
    HudLayout,
    Typography,
    AssetPrompt,
    DesignSpec,
)
from .services import (
    get_palette,
    get_layout,
    get_typography,
    get_asset_prompt,
    generate_design,
    SUPPORTED_GENRES,
)
from .api import router

__all__ = [
    "ColorPalette",
    "HudLayout",
    "Typography",
    "AssetPrompt",
    "DesignSpec",
    "get_palette",
    "get_layout",
    "get_typography",
    "get_asset_prompt",
    "generate_design",
    "SUPPORTED_GENRES",
    "router",
]
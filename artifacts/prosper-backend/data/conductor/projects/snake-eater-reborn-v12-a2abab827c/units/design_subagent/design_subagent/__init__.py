"""Design Subagent package.

Provides genre-aware color palettes, HUD layouts, typography, and asset prompts
for the Snake Eater Reborn game.
"""

from .api import app
from .models import (
    AssetPrompt,
    ColorPalette,
    DesignSpec,
    HUDLayout,
    Typography,
)
from .services import (
    generate_asset_prompt,
    generate_design_spec,
    generate_hud,
    generate_palette,
    generate_typography,
)

__all__ = [
    "app",
    "AssetPrompt",
    "ColorPalette",
    "DesignSpec",
    "HUDLayout",
    "Typography",
    "generate_asset_prompt",
    "generate_design_spec",
    "generate_hud",
    "generate_palette",
    "generate_typography",
]
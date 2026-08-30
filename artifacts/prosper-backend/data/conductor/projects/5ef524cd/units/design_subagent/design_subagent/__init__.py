"""Design Subagent package.

Provides genre-aware design specifications for the space MMO:
color palettes, typography, HUD layout, and asset prompt generation.
"""

from .design_spec import (
    DesignSpec,
    get_design_spec,
    get_color_palette,
    get_typography,
    get_hud_layout,
    generate_asset_prompt,
)

__all__ = [
    "DesignSpec",
    "get_design_spec",
    "get_color_palette",
    "get_typography",
    "get_hud_layout",
    "generate_asset_prompt",
]
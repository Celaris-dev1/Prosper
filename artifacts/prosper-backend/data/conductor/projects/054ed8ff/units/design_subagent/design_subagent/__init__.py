"""Design Subagent package.

Provides genre-aware design specifications (palette, typography, HUD layout,
asset prompts) for the Phaser platformer.
"""

from .design_spec import (
    DesignSpec,
    get_design_spec,
    PALETTES,
    TYPOGRAPHY,
    HUD_LAYOUT,
    ASSET_PROMPTS,
)

__all__ = [
    "DesignSpec",
    "get_design_spec",
    "PALETTES",
    "TYPOGRAPHY",
    "HUD_LAYOUT",
    "ASSET_PROMPTS",
]
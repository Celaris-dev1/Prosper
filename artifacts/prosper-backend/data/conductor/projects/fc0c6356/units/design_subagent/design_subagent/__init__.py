"""
Design Subagent package.

Provides genre-aware design specifications (color palette, HUD layout,
typography, and asset prompts) for the Sky Colony Defense project.
"""

from .design_specs import DesignSpec, PALETTE, HUD_LAYOUT, TYPOGRAPHY
from .asset_prompts import ASSET_PROMPTS

__all__ = [
    "DesignSpec",
    "PALETTE",
    "HUD_LAYOUT",
    "TYPOGRAPHY",
    "ASSET_PROMPTS",
]
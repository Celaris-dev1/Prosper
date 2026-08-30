"""Design Subagent package.

Provides genre-aware design specifications (color palette, HUD layout,
typography, asset prompts) for the Celaris project.
"""

from .models import (
    ColorPalette,
    HUDLayout,
    Typography,
    AssetPrompt,
    DesignSpec,
)
from .design_service import (
    get_design_spec,
    get_all_design_specs,
    generate_asset_prompt,
    ALLOWED_GENRES,
)

__all__ = [
    "ColorPalette",
    "HUDLayout",
    "Typography",
    "AssetPrompt",
    "DesignSpec",
    "get_design_spec",
    "get_all_design_specs",
    "generate_asset_prompt",
    "ALLOWED_GENRES",
]
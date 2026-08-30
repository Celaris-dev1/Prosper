"""Design Subagent package.

Provides genre-aware design specifications (color palette, typography,
HUD layout, and asset prompts) for the Snake Eater Arcade Deck.
"""

from .models import (
    AssetPrompt,
    ColorPalette,
    DesignSpec,
    Genre,
    HudLayout,
    Typography,
)
from .services import generate_design_spec, list_genres

__all__ = [
    "AssetPrompt",
    "ColorPalette",
    "DesignSpec",
    "Genre",
    "HudLayout",
    "Typography",
    "generate_design_spec",
    "list_genres",
]
"""Design Subagent — genre-aware color palettes, HUD layout, typography, and
asset prompts for Snake Eater Arcade Deluxe.

This package exposes the public API of the design service: data models, the
design service itself, and the FastAPI router.
"""

from .models import (
    AssetPrompt,
    ColorPalette,
    DesignSystem,
    Genre,
    HudLayout,
    HudMode,
    Typography,
    TypographyStyle,
)
from .services import DesignService
from .api import router

__all__ = [
    "AssetPrompt",
    "ColorPalette",
    "DesignService",
    "DesignSystem",
    "Genre",
    "HudLayout",
    "HudMode",
    "Typography",
    "TypographyStyle",
    "router",
]
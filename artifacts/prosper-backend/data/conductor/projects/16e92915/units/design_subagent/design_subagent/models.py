"""Data models for the design subagent.

All models are Pydantic v2 models so they can be validated at the API boundary
and serialized directly to JSON for downstream consumers (renderer, HUD, audio,
and asset-generation systems).
"""

from enum import Enum
from typing import Dict, List

from pydantic import BaseModel, Field


class Genre(str, Enum):
    """Supported visual genres for the game."""

    ARCADE = "arcade"
    NEON = "neon"
    RETRO = "retro"
    CYBER = "cyber"
    FOREST = "forest"


class HudMode(str, Enum):
    """Supported HUD layout modes."""

    CLASSIC = "classic"
    COMPACT = "compact"
    FULL = "full"


class TypographyStyle(str, Enum):
    """Supported typography styles."""

    RETRO = "retro"
    MODERN = "modern"
    PIXEL = "pixel"


class ColorPalette(BaseModel):
    """A complete, genre-aware color palette.

    All colors are hex strings in the form ``#rrggbb``.
    """

    name: str = Field(..., min_length=1, max_length=64)
    background: str = Field(..., pattern=r"^#[0-9a-fA-F]{6}$")
    snake_head: str = Field(..., pattern=r"^#[0-9a-fA-F]{6}$")
    snake_body: str = Field(..., pattern=r"^#[0-9a-fA-F]{6}$")
    food: str = Field(..., pattern=r"^#[0-9a-fA-F]{6}$")
    powerup: str = Field(..., pattern=r"^#[0-9a-fA-F]{6}$")
    obstacle: str = Field(..., pattern=r"^#[0-9a-fA-F]{6}$")
    text_primary: str = Field(..., pattern=r"^#[0-9a-fA-F]{6}$")
    text_secondary: str = Field(..., pattern=r"^#[0-9a-fA-F]{6}$")
    accent: str = Field(..., pattern=r"^#[0-9a-fA-F]{6}$")


class HudLayout(BaseModel):
    """Screen-space placement of HUD elements.

    Positions are expressed as anchor strings such as ``"top-left"``,
    ``"top-right"``, ``"bottom-left"``, ``"bottom-right"``, or ``"top-center"``.
    """

    mode: str = Field(..., min_length=1, max_length=32)
    score_position: str = Field(..., min_length=1, max_length=32)
    high_score_position: str = Field(..., min_length=1, max_length=32)
    lives_position: str = Field(..., min_length=1, max_length=32)
    level_position: str = Field(..., min_length=1, max_length=32)
    powerup_status_position: str = Field(..., min_length=1, max_length=32)
    font_sizes: Dict[str, int] = Field(
        ...,
        description="Named font sizes in pixels, e.g. {'score': 24, 'title': 48}.",
    )


class Typography(BaseModel):
    """Typography tokens for the game UI."""

    style: str = Field(..., min_length=1, max_length=32)
    font_family: str = Field(..., min_length=1, max_length=128)
    title_size: int = Field(..., ge=8, le=256)
    hud_size: int = Field(..., ge=8, le=128)
    body_size: int = Field(..., ge=8, le=128)
    title_color: str = Field(..., pattern=r"^#[0-9a-fA-F]{6}$")
    body_color: str = Field(..., pattern=r"^#[0-9a-fA-F]{6}$")


class AssetPrompt(BaseModel):
    """A prompt for generating a game asset (sprite, tile, or sound)."""

    prompt_id: str = Field(..., min_length=1, max_length=64)
    category: str = Field(..., min_length=1, max_length=32)
    prompt_text: str = Field(..., min_length=1, max_length=1024)
    style_tags: List[str] = Field(default_factory=list, max_length=16)


class DesignSystem(BaseModel):
    """The full design system: palette + HUD + typography + asset prompts."""

    palette: ColorPalette
    hud_layout: HudLayout
    typography: Typography
    asset_prompts: List[AssetPrompt] = Field(default_factory=list)
"""Pydantic models for design specifications."""

from enum import Enum
from typing import List, Optional

from pydantic import BaseModel, Field


class Genre(str, Enum):
    """Supported game genres for design generation."""

    ARCADE = "arcade"
    RETRO = "retro"
    NEON = "neon"
    CYBERPUNK = "cyberpunk"
    CLASSIC = "classic"


class ColorPalette(BaseModel):
    """Color palette for the game UI and assets."""

    primary: str = Field(..., description="Primary UI color (hex)")
    secondary: str = Field(..., description="Secondary UI color (hex)")
    accent: str = Field(..., description="Accent color (hex)")
    background: str = Field(..., description="Background color (hex)")
    text: str = Field(..., description="Text color (hex)")


class Typography(BaseModel):
    """Typography settings for the game HUD and menus."""

    font_family: str = Field(..., description="CSS font family")
    heading_size: int = Field(..., ge=8, le=128, description="Heading font size in px")
    body_size: int = Field(..., ge=8, le=128, description="Body font size in px")
    letter_spacing: float = Field(..., ge=0.0, le=10.0, description="Letter spacing in px")


class HudLayout(BaseModel):
    """Layout positions for HUD elements (normalized 0-1 coordinates)."""

    score_position: tuple[float, float] = Field(
        ..., description="(x, y) normalized position for score"
    )
    lives_position: tuple[float, float] = Field(
        ..., description="(x, y) normalized position for lives"
    )
    powerup_position: tuple[float, float] = Field(
        ..., description="(x, y) normalized position for power-up indicator"
    )
    message_position: tuple[float, float] = Field(
        ..., description="(x, y) normalized position for messages"
    )


class AssetPrompt(BaseModel):
    """Prompt for generating a specific game asset."""

    asset_type: str = Field(..., description="Type of asset (e.g., 'background', 'snake_head')")
    prompt: str = Field(..., description="Text prompt for asset generation")


class DesignSpec(BaseModel):
    """Complete design specification for a genre."""

    genre: Genre
    palette: ColorPalette
    typography: Typography
    hud_layout: HudLayout
    asset_prompts: List[AssetPrompt] = Field(..., description="List of asset generation prompts")
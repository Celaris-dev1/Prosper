"""Pydantic models for design configuration."""

from typing import Dict, List, Optional
from pydantic import BaseModel, Field, field_validator


class ColorPalette(BaseModel):
    """Color palette for the game."""

    primary: str = Field(..., description="Primary color (hex)")
    secondary: str = Field(..., description="Secondary color (hex)")
    accent: str = Field(..., description="Accent color (hex)")
    background: str = Field(..., description="Background color (hex)")
    text: str = Field(..., description="Text color (hex)")
    ui_border: str = Field(..., description="UI border color (hex)")

    @field_validator("*")
    @classmethod
    def validate_hex(cls, v: str) -> str:
        """Ensure hex color format."""
        if not v.startswith("#") or len(v) != 7:
            raise ValueError("Color must be a 7-character hex string like #RRGGBB")
        try:
            int(v[1:], 16)
        except ValueError:
            raise ValueError("Invalid hex color")
        return v


class HUDLayout(BaseModel):
    """HUD layout configuration."""

    score_position: str = Field(..., description="Position of score display")
    score_font_size: int = Field(..., ge=8, le=72, description="Score font size")
    lives_position: str = Field(..., description="Position of lives display")
    lives_font_size: int = Field(..., ge=8, le=72, description="Lives font size")
    message_position: str = Field(..., description="Position of game messages")
    message_font_size: int = Field(..., ge=8, le=72, description="Message font size")
    hud_opacity: float = Field(..., ge=0.0, le=1.0, description="HUD opacity")


class Typography(BaseModel):
    """Typography configuration."""

    font_family: str = Field(..., description="Font family name")
    title_size: int = Field(..., ge=16, le=128, description="Title font size")
    body_size: int = Field(..., ge=8, le=64, description="Body font size")
    button_size: int = Field(..., ge=8, le=64, description="Button font size")
    letter_spacing: float = Field(..., ge=0.0, le=10.0, description="Letter spacing")


class AssetPrompt(BaseModel):
    """Prompt for generating a game asset."""

    asset_type: str = Field(..., description="Type of asset (e.g., snake, food, background)")
    prompt: str = Field(..., description="Text prompt for asset generation")
    style: str = Field(..., description="Art style hint")


class DesignConfig(BaseModel):
    """Complete design configuration for a genre."""

    genre: str = Field(..., description="Game genre")
    palette: ColorPalette
    hud: HUDLayout
    typography: Typography
    asset_prompts: List[AssetPrompt] = Field(default_factory=list)

    @field_validator("genre")
    @classmethod
    def validate_genre(cls, v: str) -> str:
        """Ensure genre is non-empty."""
        if not v.strip():
            raise ValueError("Genre cannot be empty")
        return v.strip()
"""
Pydantic models for design specifications.
"""

from typing import Dict, List, Optional

from pydantic import BaseModel, Field, field_validator


class ColorPalette(BaseModel):
    """Color palette for the game."""

    primary: str = Field(..., description="Main action color")
    secondary: str = Field(..., description="Secondary accent color")
    accent: str = Field(..., description="Highlight / emphasis color")
    background: str = Field(..., description="Background color")
    text: str = Field(..., description="Text color")

    @field_validator("primary", "secondary", "accent", "background", "text")
    @classmethod
    def validate_hex(cls, v: str) -> str:
        """Ensure colors are valid hex codes."""
        if not v.startswith("#") or len(v) != 7:
            raise ValueError("Color must be a 7-character hex code like #RRGGBB")
        try:
            int(v[1:], 16)
        except ValueError:
            raise ValueError("Invalid hex color")
        return v


class HUDLayout(BaseModel):
    """Layout configuration for the HUD."""

    score_position: str = Field(..., description="Position of score display")
    health_position: str = Field(..., description="Position of health display")
    font_size: int = Field(..., ge=8, le=72, description="Base font size for HUD")
    padding: int = Field(..., ge=0, le=50, description="Padding around HUD elements")


class Typography(BaseModel):
    """Typography settings."""

    font_family: str = Field(..., description="Primary font family")
    fallback_fonts: List[str] = Field(default_factory=list, description="Fallback fonts")
    base_size: int = Field(..., ge=8, le=72, description="Base font size")
    heading_size: int = Field(..., ge=8, le=96, description="Heading font size")


class AssetPrompt(BaseModel):
    """Prompt for generating a game asset."""

    asset_type: str = Field(..., description="Type of asset (e.g., snake, food, background)")
    prompt: str = Field(..., description="Detailed prompt for asset generation")
    style: str = Field(..., description="Art style (e.g., pixel art, vector)")


class DesignSpec(BaseModel):
    """Complete design specification for a genre."""

    genre: str = Field(..., description="Game genre")
    palette: ColorPalette
    hud: HUDLayout
    typography: Typography
    asset_prompts: List[AssetPrompt] = Field(default_factory=list)
    metadata: Dict[str, str] = Field(default_factory=dict, description="Additional metadata")
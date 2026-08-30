"""Pydantic models for design configuration."""

from typing import Dict, List, Optional

from pydantic import BaseModel, Field, field_validator


class ColorPalette(BaseModel):
    """A set of named colors used across the game UI."""

    primary: str = Field(..., description="Main action color (e.g., ship, buttons)")
    secondary: str = Field(..., description="Supporting color (e.g., enemy, highlights)")
    accent: str = Field(..., description="Accent color for alerts and power-ups")
    background: str = Field(..., description="Deep space background color")
    foreground: str = Field(..., description="Text and HUD foreground color")
    danger: str = Field(..., description="Health/danger indicator color")

    @field_validator("*")
    @classmethod
    def validate_hex(cls, v: str) -> str:
        """Ensure colors are valid hex strings."""
        if not v.startswith("#") or len(v) != 7:
            raise ValueError(f"Invalid hex color: {v}")
        try:
            int(v[1:], 16)
        except ValueError:
            raise ValueError(f"Invalid hex color: {v}")
        return v


class Typography(BaseModel):
    """Font choices and size scale for the game UI."""

    font_family: str = Field(..., description="Primary font family")
    heading_size: int = Field(..., ge=12, le=72, description="Heading font size (px)")
    body_size: int = Field(..., ge=8, le=48, description="Body font size (px)")
    small_size: int = Field(..., ge=6, le=24, description="Small/caption font size (px)")


class HUDLayout(BaseModel):
    """Positioning of HUD elements on screen (0-1 relative coordinates)."""

    score_position: tuple[float, float] = Field(..., description="(x, y) for score")
    health_position: tuple[float, float] = Field(..., description="(x, y) for health bar")
    wave_position: tuple[float, float] = Field(..., description="(x, y) for wave indicator")
    pause_position: tuple[float, float] = Field(..., description="(x, y) for pause button")

    @field_validator("*")
    @classmethod
    def validate_coordinates(cls, v: tuple[float, float]) -> tuple[float, float]:
        """Ensure coordinates are within [0,1]."""
        if not (0.0 <= v[0] <= 1.0 and 0.0 <= v[1] <= 1.0):
            raise ValueError(f"Coordinates must be in [0,1]: {v}")
        return v


class AssetPrompt(BaseModel):
    """A prompt for generating a game asset via an image model."""

    name: str = Field(..., description="Asset identifier (e.g., 'player_ship')")
    prompt: str = Field(..., description="Detailed text prompt for asset generation")
    style: str = Field(..., description="Art style hint (e.g., 'pixel art', 'vector')")
    dimensions: tuple[int, int] = Field(..., description="Width x height in pixels")


class DesignConfig(BaseModel):
    """Complete design specification for the game."""

    genre: str = Field(..., description="Game genre (e.g., 'space shooter')")
    palette: ColorPalette
    typography: Typography
    hud_layout: HUDLayout
    asset_prompts: List[AssetPrompt] = Field(..., min_length=1)
    metadata: Dict[str, str] = Field(default_factory=dict, description="Extra metadata")
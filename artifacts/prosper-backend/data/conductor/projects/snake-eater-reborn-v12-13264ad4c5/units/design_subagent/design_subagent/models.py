"""Data models for design specifications."""

from typing import List, Optional

from pydantic import BaseModel, Field, field_validator


class ColorPalette(BaseModel):
    """Color palette for the game."""

    primary: str = Field(..., description="Primary color (hex)")
    secondary: str = Field(..., description="Secondary color (hex)")
    accent: str = Field(..., description="Accent color (hex)")
    background: str = Field(..., description="Background color (hex)")
    text: str = Field(..., description="Text color (hex)")
    ui: str = Field(..., description="UI element color (hex)")

    @field_validator("primary", "secondary", "accent", "background", "text", "ui")
    @classmethod
    def validate_hex(cls, v: str) -> str:
        """Ensure hex color format."""
        if not v.startswith("#") or len(v) != 7:
            raise ValueError("Color must be a 7-character hex string (e.g. #RRGGBB)")
        try:
            int(v[1:], 16)
        except ValueError:
            raise ValueError("Invalid hex color")
        return v


class Typography(BaseModel):
    """Typography settings."""

    font_family: str = Field(..., description="Main font family")
    heading_font: str = Field(..., description="Font for headings")
    base_size: int = Field(..., ge=8, le=72, description="Base font size in px")
    heading_size: int = Field(..., ge=12, le=120, description="Heading font size in px")
    line_height: float = Field(1.4, ge=1.0, le=2.0, description="Line height multiplier")


class HudLayout(BaseModel):
    """HUD layout positions (as fractions of screen dimensions)."""

    score_position: str = Field(..., description="Position of score (e.g. 'top-left')")
    health_position: str = Field(..., description="Position of health bar")
    minimap_position: Optional[str] = Field(None, description="Position of minimap")
    inventory_position: Optional[str] = Field(None, description="Position of inventory")
    padding: int = Field(10, ge=0, le=100, description="Padding from screen edges in px")


class AssetPrompt(BaseModel):
    """Prompt for generating a game asset."""

    asset_type: str = Field(..., description="Type of asset (e.g. 'snake', 'food')")
    prompt: str = Field(..., description="Text prompt for asset generation")
    style: str = Field(..., description="Art style (e.g. 'pixel', 'vector')")


class DesignSpec(BaseModel):
    """Complete design specification for a genre."""

    genre: str = Field(..., description="Game genre (e.g. 'desert', 'space')")
    palette: ColorPalette
    typography: Typography
    hud_layout: HudLayout
    asset_prompts: List[AssetPrompt] = Field(default_factory=list)

    @field_validator("genre")
    @classmethod
    def validate_genre(cls, v: str) -> str:
        """Ensure genre is non-empty and lowercase."""
        v = v.strip().lower()
        if not v:
            raise ValueError("Genre cannot be empty")
        return v
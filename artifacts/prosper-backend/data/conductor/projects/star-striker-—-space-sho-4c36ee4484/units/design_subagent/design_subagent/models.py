"""Data models for design specifications."""

from pydantic import BaseModel, Field
from typing import Dict, List, Optional


class ColorPalette(BaseModel):
    """Color palette for the game's visual theme."""
    primary: str = Field(..., description="Main UI color")
    secondary: str = Field(..., description="Secondary UI color")
    accent: str = Field(..., description="Highlight/accent color")
    background: str = Field(..., description="Background color")
    foreground: str = Field(..., description="Foreground/text color")
    player: str = Field(..., description="Player ship color")
    enemy: str = Field(..., description="Enemy ship color")
    asteroid: str = Field(..., description="Asteroid color")
    bullet: str = Field(..., description="Player bullet color")
    enemy_bullet: str = Field(..., description="Enemy bullet color")


class HUDLayout(BaseModel):
    """Positions and sizes for HUD elements."""
    score: Dict[str, int] = Field(..., description="x, y, font_size")
    lives: Dict[str, int] = Field(..., description="x, y, icon_size")
    health: Dict[str, int] = Field(..., description="x, y, bar_width, bar_height")
    wave: Dict[str, int] = Field(..., description="x, y, font_size")
    message: Dict[str, int] = Field(..., description="x, y, font_size")


class Typography(BaseModel):
    """Font family and size guidelines."""
    font_family: str = Field(..., description="Primary font family")
    title_size: int = Field(..., description="Title font size")
    subtitle_size: int = Field(..., description="Subtitle font size")
    body_size: int = Field(..., description="Body text font size")
    hud_size: int = Field(..., description="HUD text font size")
    bold_weight: int = Field(..., description="Bold font weight")
    normal_weight: int = Field(..., description="Normal font weight")


class AssetPrompts(BaseModel):
    """Prompts for generating game assets via AI image tools."""
    player_ship: str = Field(..., description="Prompt for player ship sprite")
    enemy_ship: str = Field(..., description="Prompt for enemy ship sprite")
    asteroid: str = Field(..., description="Prompt for asteroid sprite")
    background: str = Field(..., description="Prompt for background")
    bullet: str = Field(..., description="Prompt for bullet sprite")
    explosion: str = Field(..., description="Prompt for explosion effect")


class DesignSpec(BaseModel):
    """Complete design specification for a genre."""
    genre: str = Field(..., description="Game genre (e.g., 'space')")
    palette: ColorPalette
    hud: HUDLayout
    typography: Typography
    asset_prompts: AssetPrompts
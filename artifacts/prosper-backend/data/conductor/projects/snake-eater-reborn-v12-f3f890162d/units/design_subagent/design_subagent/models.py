"""Data models for the Design Subagent."""

from pydantic import BaseModel, Field


class ColorPalette(BaseModel):
    """Color palette for the game UI."""

    primary: str = Field(..., description="Primary color hex")
    secondary: str = Field(..., description="Secondary color hex")
    accent: str = Field(..., description="Accent color hex")
    background: str = Field(..., description="Background color hex")
    text: str = Field(..., description="Text color hex")
    danger: str = Field(..., description="Danger color hex")
    success: str = Field(..., description="Success color hex")
    warning: str = Field(..., description="Warning color hex")


class HUDLayout(BaseModel):
    """Layout configuration for the heads-up display."""

    score_position: str = Field(..., description="Position of score display")
    length_position: str = Field(..., description="Position of length display")
    speed_position: str = Field(..., description="Position of speed display")
    minimap_position: str = Field(..., description="Position of minimap")
    pause_button_position: str = Field(..., description="Position of pause button")
    layout_style: str = Field(..., description="Layout style (e.g., corners, top-center)")


class Typography(BaseModel):
    """Typography settings for the game UI."""

    font_family: str = Field(..., description="Font family for UI")
    title_size: int = Field(..., description="Title font size in px")
    body_size: int = Field(..., description="Body font size in px")
    hud_size: int = Field(..., description="HUD font size in px")
    button_size: int = Field(..., description="Button font size in px")
    letter_spacing: float = Field(..., description="Letter spacing in px")


class AssetPrompt(BaseModel):
    """Prompt for generating game assets."""

    prompt: str = Field(..., description="Prompt for generating game assets")
    negative_prompt: str = Field(..., description="Negative prompt to avoid")
    style: str = Field(..., description="Art style")
    resolution: str = Field(..., description="Resolution for assets")


class DesignSpec(BaseModel):
    """Complete design specification for a genre."""

    palette: ColorPalette
    hud: HUDLayout
    typography: Typography
    asset_prompt: AssetPrompt
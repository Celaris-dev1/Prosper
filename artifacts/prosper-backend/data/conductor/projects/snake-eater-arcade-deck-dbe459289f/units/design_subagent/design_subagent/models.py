from typing import List
from pydantic import BaseModel, Field

class ColorPalette(BaseModel):
    primary: str = Field(..., description="Primary color hex")
    secondary: str = Field(..., description="Secondary color hex")
    accent: str = Field(..., description="Accent color hex")
    background: str = Field(..., description="Background color hex")
    text: str = Field(..., description="Text color hex")
    danger: str = Field("#ff0000", description="Danger/error color hex")

class HudLayout(BaseModel):
    score_position: str = Field("top-left", description="Position of score display")
    lives_position: str = Field("top-right", description="Position of lives display")
    powerup_position: str = Field("bottom-center", description="Position of power-up indicator")
    font_size: int = Field(24, ge=8, le=72, description="Base font size for HUD")

class Typography(BaseModel):
    font_family: str = Field("Press Start 2P", description="Primary font family")
    heading_size: int = Field(32, ge=16, le=128, description="Heading font size")
    body_size: int = Field(16, ge=8, le=64, description="Body font size")
    weight: str = Field("bold", description="Font weight")

class AssetPrompt(BaseModel):
    id: str = Field(..., description="Unique asset identifier")
    description: str = Field(..., description="Prompt describing the asset")
    style: str = Field("pixel art", description="Art style for the asset")

class DesignSpec(BaseModel):
    genre: str = Field(..., description="Game genre")
    palette: ColorPalette
    hud: HudLayout
    typography: Typography
    asset_prompts: List[AssetPrompt]
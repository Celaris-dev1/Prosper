from typing import List, Optional
from pydantic import BaseModel, Field, validator

class ColorPalette(BaseModel):
    primary: str
    secondary: str
    accent: str
    background: str
    text: str
    muted: str

    @validator("primary", "secondary", "accent", "background", "text", "muted")
    def validate_hex(cls, v):
        if not v.startswith("#") or len(v) != 7:
            raise ValueError("Color must be a hex string like #RRGGBB")
        try:
            int(v[1:], 16)
        except ValueError:
            raise ValueError("Invalid hex color")
        return v

class HUDElement(BaseModel):
    name: str
    position: str
    size: str
    opacity: float = Field(ge=0.0, le=1.0)

class HUDLayout(BaseModel):
    layout_type: str
    elements: List[HUDElement] = []

class Typography(BaseModel):
    font_family: str
    heading_font: str
    body_font: str
    base_size: int = Field(ge=8, le=32)
    scale_factor: float = Field(ge=1.0, le=2.0)

class AssetPrompt(BaseModel):
    asset_type: str
    prompt: str
    style: str

class DesignSpec(BaseModel):
    genre: str
    palette: ColorPalette
    hud: HUDLayout
    typography: Typography
    asset_prompts: List[AssetPrompt] = []
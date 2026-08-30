from pydantic import BaseModel
from typing import Dict, Any

class ColorPalette(BaseModel):
    primary: str
    secondary: str
    accent: str
    background: str
    text: str

class HUDLayout(BaseModel):
    top_bar: Dict[str, Any]
    bottom_bar: Dict[str, Any]
    left_panel: Dict[str, Any]
    right_panel: Dict[str, Any]

class Typography(BaseModel):
    font_family: str
    base_size: int
    heading_size: int
    subheading_size: int

class AssetPrompts(BaseModel):
    character: str
    environment: str
    ui: str

class DesignSpec(BaseModel):
    genre: str
    color_palette: ColorPalette
    hud_layout: HUDLayout
    typography: Typography
    asset_prompts: AssetPrompts
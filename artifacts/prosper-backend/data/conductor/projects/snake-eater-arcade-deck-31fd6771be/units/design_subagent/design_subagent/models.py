from enum import Enum
from typing import List, Dict, Any
from pydantic import BaseModel, Field

class Genre(str, Enum):
    ARCADE = "arcade"
    PUZZLE = "puzzle"
    RPG = "rpg"
    SHOOTER = "shooter"

class ColorPalette(BaseModel):
    primary: str
    secondary: str
    accent: str
    background: str
    text: str

class HUDLayout(BaseModel):
    top_left: str
    top_right: str
    bottom_left: str
    bottom_right: str
    center: str

class Typography(BaseModel):
    font_family: str
    font_size: int
    font_weight: str

class AssetPrompt(BaseModel):
    background: str
    player: str
    enemy: str
    powerup: str

class DesignSpec(BaseModel):
    genre: Genre
    palette: ColorPalette
    hud: HUDLayout
    typography: Typography
    asset_prompts: AssetPrompt
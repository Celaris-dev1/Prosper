from dataclasses import dataclass, field
from typing import List

@dataclass
class ColorPalette:
    primary: str
    secondary: str
    accent: str
    background: str
    text: str
    fruit_colors: List[str] = field(default_factory=list)
    bomb_color: str = "#000000"
    basket_color: str = "#8B4513"

@dataclass
class HUDLayout:
    score_position: str = "top-left"
    lives_position: str = "top-right"
    timer_position: str = "top-center"
    font_size: int = 24
    padding: int = 10

@dataclass
class Typography:
    font_family: str = "Arial, sans-serif"
    title_size: int = 48
    body_size: int = 24
    color: str = "#FFFFFF"

@dataclass
class AssetPrompt:
    fruit: str
    bomb: str
    basket: str
    background: str

@dataclass
class DesignSpec:
    genre: str
    palette: ColorPalette
    hud: HUDLayout
    typography: Typography
    asset_prompts: AssetPrompt
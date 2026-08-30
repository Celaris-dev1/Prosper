from dataclasses import dataclass
from typing import Tuple

@dataclass
class ColorPalette:
    background: str
    primary: str
    secondary: str
    accent: str
    text: str
    danger: str

@dataclass
class Typography:
    font_family: str
    title_size: int
    subtitle_size: int
    body_size: int
    hud_size: int

@dataclass
class HUDLayout:
    score_position: Tuple[float, float]
    lives_position: Tuple[float, float]
    timer_position: Tuple[float, float]
    banner_position: Tuple[float, float]

@dataclass
class AssetPrompts:
    basket: str
    fruit: str
    bomb: str
    background: str

@dataclass
class DesignSpec:
    genre: str
    palette: ColorPalette
    typography: Typography
    hud_layout: HUDLayout
    asset_prompts: AssetPrompts
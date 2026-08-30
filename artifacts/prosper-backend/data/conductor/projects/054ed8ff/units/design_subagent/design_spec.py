from dataclasses import dataclass
from typing import Tuple

@dataclass
class ColorPalette:
    background: str
    primary: str
    secondary: str
    accent: str
    text: str
    obstacle: str
    coin: str
    platform: str

@dataclass
class HUDLayout:
    score_position: Tuple[int, int]
    lives_position: Tuple[int, int]
    timer_position: Tuple[int, int]
    font_size: int
    padding: int

@dataclass
class Typography:
    font_family: str
    title_size: int
    subtitle_size: int
    body_size: int
    hud_size: int

@dataclass
class AssetPrompts:
    player: str
    coin: str
    platform: str
    obstacle: str
    background: str

@dataclass
class DesignSpec:
    genre: str
    palette: ColorPalette
    hud: HUDLayout
    typography: Typography
    assets: AssetPrompts
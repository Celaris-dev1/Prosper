from dataclasses import dataclass, field
from typing import Dict, List, Optional


@dataclass
class ColorPalette:
    primary: str
    secondary: str
    accent: str
    background: str
    foreground: str
    danger: str
    success: str


@dataclass
class HUDLayout:
    health_position: str
    coin_position: str
    timer_position: str
    score_position: str
    minimap_position: Optional[str] = None


@dataclass
class Typography:
    font_family: str
    title_size: int
    subtitle_size: int
    body_size: int
    hud_size: int
    weight_bold: str
    weight_normal: str


@dataclass
class AssetPrompt:
    background: str
    character: str
    enemy: str
    coin: str
    tile: str


@dataclass
class DesignSpec:
    genre: str
    palette: ColorPalette
    hud: HUDLayout
    typography: Typography
    asset_prompts: AssetPrompt
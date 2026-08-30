from dataclasses import dataclass, field
from typing import List, Tuple
from enum import Enum


class Genre(str, Enum):
    NEON = "neon"
    CYBERPUNK = "cyberpunk"
    SPACE = "space"
    RETRO = "retro"


@dataclass
class ColorPalette:
    primary: str
    secondary: str
    accent: str
    background: str
    text: str
    danger: str
    success: str
    warning: str
    extra: List[str] = field(default_factory=list)


@dataclass
class HudLayout:
    score_position: Tuple[float, float]
    lives_position: Tuple[float, float]
    health_position: Tuple[float, float]
    weapon_position: Tuple[float, float]
    minimap_position: Tuple[float, float]
    font_size_scale: float = 1.0


@dataclass
class Typography:
    font_family: str
    base_size: int
    heading_size: int
    subheading_size: int
    body_size: int
    weight_normal: str
    weight_bold: str


@dataclass
class AssetPrompt:
    ship: str
    enemy: str
    background: str
    projectile: str
    explosion: str
    powerup: str


@dataclass
class DesignSpec:
    genre: Genre
    palette: ColorPalette
    hud: HudLayout
    typography: Typography
    asset_prompts: AssetPrompt
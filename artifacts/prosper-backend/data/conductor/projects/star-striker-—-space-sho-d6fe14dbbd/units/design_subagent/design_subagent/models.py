from dataclasses import dataclass
from typing import List, Optional

@dataclass
class ColorPalette:
    primary: str
    secondary: str
    accent: str
    background: str
    text: str

@dataclass
class HUDLayout:
    score_position: str
    health_position: str
    ammo_position: str
    minimap_position: Optional[str] = None

@dataclass
class Typography:
    font_family: str
    base_size: int
    heading_size: int
    weight: str

@dataclass
class AssetPrompt:
    kind: str
    prompt: str
    style: str

@dataclass
class DesignSpec:
    genre: str
    palette: ColorPalette
    hud: HUDLayout
    typography: Typography
    asset_prompts: List[AssetPrompt]
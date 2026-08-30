from dataclasses import dataclass, field
from typing import Dict, List, Optional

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

@dataclass
class HUDLayout:
    health_bar: Dict[str, float]
    shield_bar: Dict[str, float]
    armor_bar: Dict[str, float]
    hull_bar: Dict[str, float]
    weapon_status: Dict[str, float]
    minimap: Dict[str, float]
    target_info: Dict[str, float]
    message_log: Dict[str, float]

@dataclass
class Typography:
    font_family: str
    base_size: int
    heading_size: int
    subheading_size: int
    body_size: int
    small_size: int
    weights: Dict[str, int]

@dataclass
class AssetPrompt:
    prompt: str
    negative_prompt: str
    style: str

@dataclass
class DesignPackage:
    genre: str
    palette: ColorPalette
    hud: HUDLayout
    typography: Typography
    asset_prompts: Dict[str, AssetPrompt]
from dataclasses import dataclass, field
from typing import List, Dict, Optional

@dataclass
class ColorPalette:
    primary: str
    secondary: str
    accent: str
    background: str
    text: str
    ui: str

@dataclass
class HudLayout:
    position: str  # e.g., "top-left", "bottom-center"
    elements: List[str]  # e.g., ["health", "score", "timer"]
    style: str  # e.g., "minimal", "ornate"

@dataclass
class Typography:
    font_family: str
    font_size: int
    font_weight: str
    color: str

@dataclass
class AssetPrompt:
    character: str
    environment: str
    ui: str
    effects: str

@dataclass
class DesignSpec:
    genre: str
    palette: ColorPalette
    hud: HudLayout
    typography: Typography
    asset_prompts: AssetPrompt
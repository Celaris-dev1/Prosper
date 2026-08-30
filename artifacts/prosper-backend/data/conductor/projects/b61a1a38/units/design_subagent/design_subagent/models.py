from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional
from enum import Enum

class Genre(Enum):
    FANTASY = "fantasy"
    SCI_FI = "sci_fi"
    MODERN = "modern"
    HISTORICAL = "historical"

@dataclass
class ColorPalette:
    primary: str
    secondary: str
    accent: str
    background: str

@dataclass
class Typography:
    heading_font: str
    body_font: str
    base_size: int

@dataclass
class HUDLayout:
    top_bar: bool
    side_bar: bool
    bottom_bar: bool
    element_positions: Dict[str, Any] = field(default_factory=dict)

@dataclass
class DesignElements:
    icons: List[str] = field(default_factory=list)
    textures: List[str] = field(default_factory=list)
    animations: List[str] = field(default_factory=list)

@dataclass
class AssetPrompt:
    name: str
    description: str
    type: str  # e.g., "icon", "background", "character"

@dataclass
class AssetPrompts:
    prompts: List[AssetPrompt] = field(default_factory=list)

@dataclass
class DesignSpec:
    genre: Genre
    palette: ColorPalette
    typography: Typography
    hud_layout: HUDLayout
    elements: DesignElements
    asset_prompts: AssetPrompts

@dataclass
class DesignRequest:
    genre: Genre
    style: str
    resolution: str
    additional_requirements: Optional[str] = None
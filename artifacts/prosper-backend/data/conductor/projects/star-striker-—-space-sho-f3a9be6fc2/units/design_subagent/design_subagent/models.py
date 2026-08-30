from dataclasses import dataclass
from typing import List, Optional


@dataclass
class Genre:
    name: str
    description: str = ""


@dataclass
class ColorPalette:
    primary: str
    secondary: str
    accent: str
    background: str


@dataclass
class Typography:
    font_family: str
    font_size: int
    line_height: float


@dataclass
class HUDLayout:
    top_bar: bool = True
    side_panel: bool = True
    bottom_bar: bool = False
    grid_columns: int = 12


@dataclass
class DesignSpec:
    genre: Genre
    layout: HUDLayout
    typography: Typography
    palette: ColorPalette
    title: str = ""


@dataclass
class AssetPrompt:
    prompt: str
    negative_prompt: str = ""
    width: int = 512
    height: int = 512
from dataclasses import dataclass
from enum import Enum
from typing import List

class Genre(Enum):
    SCIENCE_FICTION = "sci-fi"
    FANTASY = "fantasy"
    REALISTIC = "realistic"

@dataclass
class ColorPalette:
    primary: str
    secondary: str
    background: str
    genre: Genre

@dataclass
class HUDLayout:
    layout_style: str
    font_size: int
    color_scheme: ColorPalette

@dataclass
class Typography:
    font_family: str
    sizes: List[int]
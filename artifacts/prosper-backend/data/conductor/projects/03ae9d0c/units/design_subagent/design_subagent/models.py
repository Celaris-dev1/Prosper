from dataclasses import dataclass


@dataclass
class ColorPalette:
    background: str
    primary: str
    secondary: str
    accent: str
    text: str
    danger: str
    success: str


@dataclass
class HUDLayout:
    score_position: str
    lives_position: str
    level_position: str
    font_size: int
    padding: int


@dataclass
class Typography:
    font_family: str
    title_size: int
    body_size: int
    hud_size: int


@dataclass
class AssetPrompt:
    background: str
    snake_head: str
    snake_body: str
    food: str
    obstacle: str


@dataclass
class DesignSpec:
    genre: str
    palette: ColorPalette
    hud: HUDLayout
    typography: Typography
    asset_prompts: AssetPrompt
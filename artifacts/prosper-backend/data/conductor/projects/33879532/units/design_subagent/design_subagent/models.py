from dataclasses import dataclass

@dataclass
class ColorPalette:
    primary: str
    secondary: str
    accent: str
    background: str
    text: str
    ui: str

@dataclass
class HUDLayout:
    score_position: str
    lives_position: str
    timer_position: str
    font_size: int
    padding: int

@dataclass
class Typography:
    font_family: str
    font_size: int
    font_weight: str
    color: str

@dataclass
class AssetPrompt:
    background: str
    player: str
    enemy: str
    collectible: str
    obstacle: str

@dataclass
class DesignSpec:
    genre: str
    palette: ColorPalette
    hud: HUDLayout
    typography: Typography
    asset_prompts: AssetPrompt
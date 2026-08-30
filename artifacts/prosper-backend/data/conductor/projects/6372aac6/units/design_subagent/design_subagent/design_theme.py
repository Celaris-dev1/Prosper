"""Data models for design themes in Celaris."""
from dataclasses import dataclass


@dataclass(frozen=True)
class ColorPalette:
    """Color palette for a design theme."""
    primary: str
    secondary: str
    accent: str
    background: str
    foreground: str
    shield: str
    armor: str
    hull: str
    success: str = "#00ff00"
    warning: str = "#ffff00"
    danger: str = "#ff0000"


@dataclass(frozen=True)
class Typography:
    """Typography settings for a design theme."""
    font_family: str
    heading_size: int
    subheading_size: int
    body_size: int
    small_size: int
    weight_normal: int = 400
    weight_bold: int = 700


@dataclass(frozen=True)
class HUDLayout:
    """HUD element positions (normalized 0-1 coordinates)."""
    health_bar_position: tuple
    shield_bar_position: tuple
    armor_bar_position: tuple
    hull_bar_position: tuple
    ammo_counter_position: tuple
    minimap_position: tuple
    message_log_position: tuple
    target_info_position: tuple
    bar_width: float = 0.2
    bar_height: float = 0.02


@dataclass(frozen=True)
class AssetPrompt:
    """Prompts for generating visual assets."""
    ship_prompt: str
    ui_prompt: str
    icon_prompt: str


@dataclass(frozen=True)
class DesignTheme:
    """Complete design theme for a ship class in a genre."""
    genre: str
    ship_class: str
    color_palette: ColorPalette
    typography: Typography
    hud_layout: HUDLayout
    asset_prompt: AssetPrompt
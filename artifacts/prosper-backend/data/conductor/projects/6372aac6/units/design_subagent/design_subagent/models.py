"""Data models for design specifications."""

from dataclasses import dataclass, field
from typing import Dict, List, Optional


@dataclass(frozen=True)
class ColorPalette:
    """Color palette for a genre."""

    primary: str
    secondary: str
    accent: str
    background: str
    text: str
    danger: str
    success: str
    warning: str


@dataclass(frozen=True)
class HUDLayout:
    """HUD layout configuration."""

    minimap_position: str  # e.g., "bottom-left"
    health_bar_position: str
    shield_bar_position: str
    weapon_status_position: str
    target_info_position: str
    message_log_position: str
    scale: float
    opacity: float


@dataclass(frozen=True)
class Typography:
    """Typography settings."""

    font_family: str
    base_size: int
    heading_size: int
    subheading_size: int
    body_size: int
    small_size: int
    weights: Dict[str, int] = field(default_factory=dict)


@dataclass(frozen=True)
class AssetPrompt:
    """Template for generating art assets."""

    ship_prompt: str
    environment_prompt: str
    ui_prompt: str


@dataclass(frozen=True)
class DesignSpec:
    """Complete design specification for a genre."""

    genre: str
    palette: ColorPalette
    hud: HUDLayout
    typography: Typography
    asset_prompt: AssetPrompt
    description: str
    tags: List[str] = field(default_factory=list)
"""Data models for design specifications."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List


@dataclass(frozen=True)
class ColorPalette:
    """Color palette for a game genre."""

    primary: str
    secondary: str
    accent: str
    background: str
    text: str


@dataclass(frozen=True)
class HUDLayout:
    """HUD layout configuration."""

    score_position: str
    lives_position: str
    timer_position: str
    font_size: int
    padding: int


@dataclass(frozen=True)
class Typography:
    """Typography settings."""

    font_family: str
    title_size: int
    body_size: int
    button_size: int


@dataclass(frozen=True)
class AssetPrompt:
    """Prompt for generating a game asset."""

    asset_type: str
    prompt: str


@dataclass(frozen=True)
class DesignSpec:
    """Complete design specification for a genre."""

    genre: str
    palette: ColorPalette
    hud: HUDLayout
    typography: Typography
    asset_prompts: List[AssetPrompt] = field(default_factory=list)
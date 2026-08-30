"""Data models for the Design Subagent.

Genre-aware color palettes, HUD layouts, typography, and asset prompts.
All models are frozen dataclasses with ``to_dict`` serialization helpers.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import List


class Genre(str, Enum):
    """Supported visual genres."""

    SCI_FI = "sci_fi"
    FANTASY = "fantasy"
    HORROR = "horror"
    CYBERPUNK = "cyberpunk"
    WESTERN = "western"
    NOIR = "noir"
    POST_APOCALYPTIC = "post_apocalyptic"
    STEAMPUNK = "steampunk"


@dataclass(frozen=True)
class ColorPalette:
    """A genre-aware color palette."""

    name: str
    background: str
    foreground: str
    accent: str
    secondary: str
    colors: List[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {
            "name": self.name,
            "background": self.background,
            "foreground": self.foreground,
            "accent": self.accent,
            "secondary": self.secondary,
            "colors": list(self.colors),
        }


@dataclass(frozen=True)
class Typography:
    """Genre-aware typography settings."""

    heading_font: str
    body_font: str
    base_size_px: int
    scale_ratio: float

    def to_dict(self) -> dict:
        return {
            "heading_font": self.heading_font,
            "body_font": self.body_font,
            "base_size_px": self.base_size_px,
            "scale_ratio": self.scale_ratio,
        }


@dataclass(frozen=True)
class HudLayout:
    """Genre-aware HUD layout description."""

    name: str
    top_bar: str
    bottom_bar: str
    left_panel: str
    right_panel: str
    center: str

    def to_dict(self) -> dict:
        return {
            "name": self.name,
            "top_bar": self.top_bar,
            "bottom_bar": self.bottom_bar,
            "left_panel": self.left_panel,
            "right_panel": self.right_panel,
            "center": self.center,
        }


@dataclass(frozen=True)
class AssetPrompt:
    """A genre-aware asset generation prompt."""

    subject: str
    genre: Genre
    style_tags: List[str]
    negative_tags: List[str]
    prompt: str

    def to_dict(self) -> dict:
        return {
            "subject": self.subject,
            "genre": self.genre.value,
            "style_tags": list(self.style_tags),
            "negative_tags": list(self.negative_tags),
            "prompt": self.prompt,
        }


@dataclass(frozen=True)
class DesignSpec:
    """Complete genre-aware design specification."""

    genre: Genre
    palette: ColorPalette
    typography: Typography
    layout: HudLayout
    asset_prompt: AssetPrompt

    def to_dict(self) -> dict:
        return {
            "genre": self.genre.value,
            "palette": self.palette.to_dict(),
            "typography": self.typography.to_dict(),
            "layout": self.layout.to_dict(),
            "asset_prompt": self.asset_prompt.to_dict(),
        }
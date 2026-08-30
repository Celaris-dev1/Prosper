"""Data models for the design subagent.

Defines the structured representations of genre-aware color palettes,
HUD layouts, typography, and asset prompts consumed by downstream systems.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List


@dataclass(frozen=True)
class ColorPalette:
    """A genre-aware color palette.

    All colors are expressed as 6-digit hex strings without the leading '#'.
    """

    name: str
    background: str
    primary: str
    secondary: str
    accent: str
    danger: str
    success: str
    text: str
    grid: str

    def as_dict(self) -> Dict[str, str]:
        """Return the palette as a plain dictionary."""
        return {
            "name": self.name,
            "background": self.background,
            "primary": self.primary,
            "secondary": self.secondary,
            "accent": self.accent,
            "danger": self.danger,
            "success": self.success,
            "text": self.text,
            "grid": self.grid,
        }


@dataclass(frozen=True)
class HudLayout:
    """Layout configuration for the in-game HUD."""

    genre: str
    score_position: str
    lives_position: str
    level_position: str
    powerup_position: str
    message_position: str
    font_size_scale: float
    padding: int

    def as_dict(self) -> Dict[str, object]:
        """Return the HUD layout as a plain dictionary."""
        return {
            "genre": self.genre,
            "score_position": self.score_position,
            "lives_position": self.lives_position,
            "level_position": self.level_position,
            "powerup_position": self.powerup_position,
            "message_position": self.message_position,
            "font_size_scale": self.font_size_scale,
            "padding": self.padding,
        }


@dataclass(frozen=True)
class Typography:
    """Typography configuration for the game."""

    genre: str
    font_family: str
    title_size: int
    hud_size: int
    body_size: int
    weight_normal: str
    weight_bold: str

    def as_dict(self) -> Dict[str, object]:
        """Return the typography as a plain dictionary."""
        return {
            "genre": self.genre,
            "font_family": self.font_family,
            "title_size": self.title_size,
            "hud_size": self.hud_size,
            "body_size": self.body_size,
            "weight_normal": self.weight_normal,
            "weight_bold": self.weight_bold,
        }


@dataclass(frozen=True)
class AssetPrompt:
    """A prompt describing an art asset to be generated."""

    kind: str
    prompt: str
    style_tags: List[str] = field(default_factory=list)

    def as_dict(self) -> Dict[str, object]:
        """Return the asset prompt as a plain dictionary."""
        return {
            "kind": self.kind,
            "prompt": self.prompt,
            "style_tags": list(self.style_tags),
        }


@dataclass(frozen=True)
class DesignSpec:
    """Complete design specification for a genre."""

    genre: str
    palette: ColorPalette
    hud: HudLayout
    typography: Typography
    asset_prompts: List[AssetPrompt] = field(default_factory=list)

    def as_dict(self) -> Dict[str, object]:
        """Return the design spec as a plain dictionary."""
        return {
            "genre": self.genre,
            "palette": self.palette.as_dict(),
            "hud": self.hud.as_dict(),
            "typography": self.typography.as_dict(),
            "asset_prompts": [p.as_dict() for p in self.asset_prompts],
        }
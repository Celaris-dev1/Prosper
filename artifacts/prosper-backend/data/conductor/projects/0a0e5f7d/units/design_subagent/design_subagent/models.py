"""Data models for design specifications."""

from dataclasses import dataclass, field
from typing import Dict, List


@dataclass(frozen=True)
class ColorPalette:
    """A set of colors used across the game UI and environment."""

    primary: str
    secondary: str
    accent: str
    background: str
    text: str
    ui_highlight: str

    def to_dict(self) -> Dict[str, str]:
        return {
            "primary": self.primary,
            "secondary": self.secondary,
            "accent": self.accent,
            "background": self.background,
            "text": self.text,
            "ui_highlight": self.ui_highlight,
        }


@dataclass(frozen=True)
class Typography:
    """Font choices and size scales."""

    font_family: str
    heading_size: int
    body_size: int
    caption_size: int
    letter_spacing: float

    def to_dict(self) -> Dict[str, object]:
        return {
            "font_family": self.font_family,
            "heading_size": self.heading_size,
            "body_size": self.body_size,
            "caption_size": self.caption_size,
            "letter_spacing": self.letter_spacing,
        }


@dataclass(frozen=True)
class HudLayout:
    """Positioning and grouping of HUD elements."""

    minimap_position: str
    health_bar_position: str
    inventory_position: str
    quest_log_position: str
    chat_position: str
    element_spacing: int

    def to_dict(self) -> Dict[str, object]:
        return {
            "minimap_position": self.minimap_position,
            "health_bar_position": self.health_bar_position,
            "inventory_position": self.inventory_position,
            "quest_log_position": self.quest_log_position,
            "chat_position": self.chat_position,
            "element_spacing": self.element_spacing,
        }


@dataclass(frozen=True)
class AssetPrompt:
    """A prompt for generating a specific game asset."""

    asset_type: str
    description: str
    style_tags: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, object]:
        return {
            "asset_type": self.asset_type,
            "description": self.description,
            "style_tags": list(self.style_tags),
        }


@dataclass(frozen=True)
class DesignSpec:
    """Complete design specification for a genre."""

    genre: str
    palette: ColorPalette
    typography: Typography
    hud_layout: HudLayout
    asset_prompts: List[AssetPrompt]

    def to_dict(self) -> Dict[str, object]:
        return {
            "genre": self.genre,
            "palette": self.palette.to_dict(),
            "typography": self.typography.to_dict(),
            "hud_layout": self.hud_layout.to_dict(),
            "asset_prompts": [p.to_dict() for p in self.asset_prompts],
        }
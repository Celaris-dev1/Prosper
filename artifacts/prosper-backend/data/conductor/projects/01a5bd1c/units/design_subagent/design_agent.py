"""
Design Subagent - genre-aware design specification generator.

Provides color palettes, HUD layouts, typography, and asset prompts
for different game genres. Consumed by downstream systems.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

# ---------------------------------------------------------------------------
# Data definitions
# ---------------------------------------------------------------------------

GENRES = {
    "fantasy": {
        "palette": ["#2E1A47", "#8B5E3C", "#C9A227", "#4A7C59", "#F2E8C6"],
        "hud_layout": {
            "health": "bottom-left",
            "mana": "bottom-left (above health)",
            "minimap": "top-right",
            "chat": "bottom-left (above mana)",
            "inventory": "right side",
            "quest_log": "left side",
        },
        "typography": {
            "font_family": "Cinzel, serif",
            "headings": {"size": 28, "weight": 700},
            "body": {"size": 16, "weight": 400},
            "ui_labels": {"size": 14, "weight": 600},
        },
        "asset_prompt_templates": {
            "character": "Fantasy {theme} character, detailed armor, magical aura, high fantasy art style",
            "environment": "Fantasy {theme} landscape, ancient ruins, mystical lighting, painterly style",
            "ui_element": "Fantasy {theme} UI frame, ornate gold borders, parchment texture, medieval style",
        },
    },
    "sci-fi": {
        "palette": ["#0A0F1E", "#1E90FF", "#00FFAA", "#FFD700", "#E0E0E0"],
        "hud_layout": {
            "health": "bottom-center",
            "shield": "bottom-center (right of health)",
            "minimap": "top-left",
            "chat": "bottom-left",
            "inventory": "right side",
            "mission_log": "left side",
        },
        "typography": {
            "font_family": "Orbitron, sans-serif",
            "headings": {"size": 26, "weight": 700},
            "body": {"size": 15, "weight": 400},
            "ui_labels": {"size": 13, "weight": 500},
        },
        "asset_prompt_templates": {
            "character": "Sci-fi {theme} character, futuristic armor, neon accents, sleek design, concept art",
            "environment": "Sci-fi {theme} environment, space station, holographic displays, cinematic lighting",
            "ui_element": "Sci-fi {theme} UI panel, holographic interface, glowing edges, minimalistic",
        },
    },
    "cyberpunk": {
        "palette": ["#0D0221", "#FF0055", "#00E5FF", "#FFD700", "#1A1A2E"],
        "hud_layout": {
            "health": "bottom-left",
            "cyberware": "bottom-left (above health)",
            "minimap": "top-right",
            "chat": "bottom-right",
            "inventory": "right side",
            "data_log": "left side",
        },
        "typography": {
            "font_family": "Rajdhani, sans-serif",
            "headings": {"size": 24, "weight": 700},
            "body": {"size": 14, "weight": 400},
            "ui_labels": {"size": 12, "weight": 600},
        },
        "asset_prompt_templates": {
            "character": "Cyberpunk {theme} character, cybernetic implants, neon-lit streets, gritty style",
            "environment": "Cyberpunk {theme} cityscape, rain-soaked streets, neon signs, dystopian atmosphere",
            "ui_element": "Cyberpunk {theme} UI widget, glitch effects, neon borders, futuristic HUD",
        },
    },
    "post-apocalyptic": {
        "palette": ["#3E2723", "#8D6E63", "#A1887F", "#D7CCC8", "#5D4037"],
        "hud_layout": {
            "health": "bottom-left",
            "stamina": "bottom-left (above health)",
            "minimap": "top-right",
            "chat": "bottom-left (above stamina)",
            "inventory": "right side",
            "survival_log": "left side",
        },
        "typography": {
            "font_family": "Special Elite, monospace",
            "headings": {"size": 22, "weight": 700},
            "body": {"size": 14, "weight": 400},
            "ui_labels": {"size": 12, "weight": 500},
        },
        "asset_prompt_templates": {
            "character": "Post-apocalyptic {theme} survivor, rugged clothing, makeshift gear, wasteland style",
            "environment": "Post-apocalyptic {theme} ruins, abandoned buildings, overgrown nature, desolate mood",
            "ui_element": "Post-apocalyptic {theme} UI frame, rusted metal, scratched surfaces, worn texture",
        },
    },
    "medieval": {
        "palette": ["#4E342E", "#795548", "#A1887F", "#D7CCC8", "#3E2723"],
        "hud_layout": {
            "health": "bottom-left",
            "stamina": "bottom-left (above health)",
            "minimap": "top-right",
            "chat": "bottom-left (above stamina)",
            "inventory": "right side",
            "quest_log": "left side",
        },
        "typography": {
            "font_family": "UnifrakturMaguntia, serif",
            "headings": {"size": 24, "weight": 700},
            "body": {"size": 15, "weight": 400},
            "ui_labels": {"size": 13, "weight": 600},
        },
        "asset_prompt_templates": {
            "character": "Medieval {theme} knight, chainmail, heraldic shield, realistic oil painting style",
            "environment": "Medieval {theme} castle, stone walls, banners, torchlight, detailed illustration",
            "ui_element": "Medieval {theme} UI border, carved wood, iron rivets, parchment background",
        },
    },
}

DEFAULT_GENRE = "fantasy"

# ---------------------------------------------------------------------------
# Validation
# ---------------------------------------------------------------------------

def _validate_genre(genre: str) -> None:
    """Raise ValueError if genre is not supported."""
    if genre not in GENRES:
        supported = ", ".join(sorted(GENRES.keys()))
        raise ValueError(f"Unsupported genre '{genre}'. Supported genres: {supported}")

def _validate_theme(theme: str) -> None:
    """Raise ValueError if theme is empty or not a string."""
    if not isinstance(theme, str) or not theme.strip():
        raise ValueError("Theme must be a non-empty string.")

# ---------------------------------------------------------------------------
# DesignAgent class
# ---------------------------------------------------------------------------

class DesignAgent:
    """Provides genre-aware design specifications."""

    def __init__(self, genre: str = DEFAULT_GENRE) -> None:
        _validate_genre(genre)
        self.genre = genre

    def set_genre(self, genre: str) -> None:
        """Change the active genre."""
        _validate_genre(genre)
        self.genre = genre

    def get_color_palette(self) -> List[str]:
        """Return the color palette for the active genre."""
        return GENRES[self.genre]["palette"]

    def get_hud_layout(self) -> Dict[str, str]:
        """Return the HUD layout mapping for the active genre."""
        return GENRES[self.genre]["hud_layout"]

    def get_typography(self) -> Dict[str, Any]:
        """Return typography settings for the active genre."""
        return GENRES[self.genre]["typography"]

    def get_asset_prompts(self, theme: str) -> Dict[str, str]:
        """Return asset prompts for the active genre and given theme."""
        _validate_theme(theme)
        templates = GENRES[self.genre]["asset_prompt_templates"]
        return {
            asset_type: template.format(theme=theme)
            for asset_type, template in templates.items()
        }

    def get_design_spec(self, theme: str) -> Dict[str, Any]:
        """Return a complete design specification for the active genre and theme."""
        return {
            "genre": self.genre,
            "palette": self.get_color_palette(),
            "hud_layout": self.get_hud_layout(),
            "typography": self.get_typography(),
            "asset_prompts": self.get_asset_prompts(theme),
        }

# ---------------------------------------------------------------------------
# Module-level convenience function
# ---------------------------------------------------------------------------

def get_design_spec(genre: str, theme: str) -> Dict[str, Any]:
    """Generate a design spec for a given genre and theme."""
    agent = DesignAgent(genre)
    return agent.get_design_spec(theme)

# ---------------------------------------------------------------------------
# Exports
# ---------------------------------------------------------------------------

__all__ = ["DesignAgent", "get_design_spec", "GENRES", "DEFAULT_GENRE"]
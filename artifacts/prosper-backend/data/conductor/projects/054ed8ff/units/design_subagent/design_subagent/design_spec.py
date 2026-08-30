"""Design specification for the Phaser platformer.

This module defines the visual and layout design system used by the game.
It is genre-aware (platformer) and provides:
- Color palettes for different themes
- Typography choices
- HUD layout coordinates
- Asset generation prompts

The data is exposed as a structured dictionary via `get_design_spec()`.
"""

from __future__ import annotations

from typing import Dict, Any, List, Union

# ---------------------------------------------------------------------------
# Color Palettes
# ---------------------------------------------------------------------------

PALETTES: Dict[str, Dict[str, str]] = {
    "forest": {
        "background": "#2d5a27",
        "platform": "#6b8e23",
        "player": "#ffd700",
        "coin": "#ffcc00",
        "enemy": "#b22222",
        "ui_text": "#ffffff",
        "ui_background": "#00000080",
        "hazard": "#ff4500",
        "particle": "#ffffff",
    },
    "desert": {
        "background": "#d2b48c",
        "platform": "#cd853f",
        "player": "#ff6347",
        "coin": "#ffd700",
        "enemy": "#8b0000",
        "ui_text": "#2f4f4f",
        "ui_background": "#f5deb3",
        "hazard": "#ff4500",
        "particle": "#ffebcd",
    },
    "night": {
        "background": "#191970",
        "platform": "#4b0082",
        "player": "#00ffff",
        "coin": "#ffd700",
        "enemy": "#ff1493",
        "ui_text": "#ffffff",
        "ui_background": "#00000080",
        "hazard": "#ff4500",
        "particle": "#87ceeb",
    },
}

DEFAULT_PALETTE = "forest"

# ---------------------------------------------------------------------------
# Typography
# ---------------------------------------------------------------------------

TYPOGRAPHY: Dict[str, Any] = {
    "font_family": "'Press Start 2P', 'Courier New', monospace",
    "sizes": {
        "title": 32,
        "hud": 16,
        "menu": 24,
        "dialog": 18,
        "small": 12,
    },
    "weights": {
        "normal": 400,
        "bold": 700,
    },
    "line_height": 1.5,
}

# ---------------------------------------------------------------------------
# HUD Layout (relative to 800x600 viewport)
# ---------------------------------------------------------------------------

HUD_LAYOUT: Dict[str, Dict[str, Union[int, float]]] = {
    "score": {"x": 20, "y": 20, "font_size": 16},
    "coins": {"x": 20, "y": 50, "font_size": 16},
    "lives": {"x": 20, "y": 80, "font_size": 16},
    "timer": {"x": 760, "y": 20, "font_size": 16},
    "message": {"x": 400, "y": 300, "font_size": 24},
}

# ---------------------------------------------------------------------------
# Asset Prompts
# ---------------------------------------------------------------------------

ASSET_PROMPTS: Dict[str, str] = {
    "player": (
        "A small, cute platformer character, 32x32 pixels, side view, "
        "wearing a red cap and blue overalls, running pose, pixel art style, "
        "transparent background."
    ),
    "coin": (
        "A golden coin, 16x16 pixels, shiny, with a dollar sign, pixel art, "
        "transparent background."
    ),
    "enemy": (
        "A simple walking mushroom enemy, 32x32 pixels, red cap with white spots, "
        "pixel art, transparent background."
    ),
    "platform": (
        "A grass-covered dirt platform tile, 32x32 pixels, seamless, pixel art, "
        "top edge green, bottom brown."
    ),
    "background": (
        "A side-scrolling platformer background, 800x600, forest theme, "
        "layered hills and trees, pixel art, no characters."
    ),
    "hazard": (
        "A spiky hazard, 32x32 pixels, gray spikes on a red base, pixel art, "
        "transparent background."
    ),
    "particle": (
        "A small white sparkle particle, 8x8 pixels, pixel art, transparent background."
    ),
}

# ---------------------------------------------------------------------------
# DesignSpec class
# ---------------------------------------------------------------------------

class DesignSpec:
    """Container for all design specifications."""

    def __init__(
        self,
        palette: str = DEFAULT_PALETTE,
        typography: Dict[str, Any] = None,
        hud_layout: Dict[str, Dict[str, Union[int, float]]] = None,
        asset_prompts: Dict[str, str] = None,
    ) -> None:
        if palette not in PALETTES:
            raise ValueError(f"Unknown palette '{palette}'. Available: {list(PALETTES.keys())}")
        self.palette_name = palette
        self.palette = PALETTES[palette]
        self.typography = typography if typography is not None else TYPOGRAPHY
        self.hud_layout = hud_layout if hud_layout is not None else HUD_LAYOUT
        self.asset_prompts = asset_prompts if asset_prompts is not None else ASSET_PROMPTS

    def to_dict(self) -> Dict[str, Any]:
        """Return the full design spec as a dictionary."""
        return {
            "palette_name": self.palette_name,
            "palette": self.palette,
            "typography": self.typography,
            "hud_layout": self.hud_layout,
            "asset_prompts": self.asset_prompts,
        }

    def validate(self) -> bool:
        """Validate that the spec contains all required keys and types."""
        required_palette_keys = {
            "background", "platform", "player", "coin", "enemy",
            "ui_text", "ui_background", "hazard", "particle",
        }
        if not required_palette_keys.issubset(self.palette.keys()):
            return False

        required_typography_keys = {"font_family", "sizes", "weights", "line_height"}
        if not required_typography_keys.issubset(self.typography.keys()):
            return False

        required_hud_keys = {"score", "coins", "lives", "timer", "message"}
        if not required_hud_keys.issubset(self.hud_layout.keys()):
            return False

        # Check HUD coordinates are within 800x600
        for key, pos in self.hud_layout.items():
            if not (0 <= pos["x"] <= 800 and 0 <= pos["y"] <= 600):
                return False

        required_asset_keys = {
            "player", "coin", "enemy", "platform", "background", "hazard", "particle"
        }
        if not required_asset_keys.issubset(self.asset_prompts.keys()):
            return False

        return True


def get_design_spec(palette: str = DEFAULT_PALETTE) -> DesignSpec:
    """Return a DesignSpec instance for the given palette."""
    return DesignSpec(palette=palette)


# ---------------------------------------------------------------------------
# Main guard for quick inspection
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    spec = get_design_spec()
    print(spec.to_dict())
    print("Valid:", spec.validate())
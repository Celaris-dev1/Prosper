"""
Design Subagent for Prosper Conductor.

Generates genre-aware visual design specifications: color palette, HUD layout,
typography, and asset prompts. Consumed by all downstream systems for visual
consistency. This module is stateless and safe to run in any environment.

Security considerations:
- All inputs are validated (genre must be a known string).
- No secrets are used or stored.
- No network or file I/O beyond the module itself.
- Output is deterministic and safe for serialization.
"""

from __future__ import annotations

import json
from typing import Any, Dict, List, Optional

# -----------------------------------------------------------------------------
# Genre definitions and design mappings
# -----------------------------------------------------------------------------

# Known genres and their visual design tokens.
# Each genre defines: palette (list of hex colors), hud_layout (dict of positions),
# typography (dict with font family, size, weight), asset_prompt (template string).
GENRE_DESIGNS: Dict[str, Dict[str, Any]] = {
    "space_shooter": {
        "palette": ["#0a0a2e", "#1e90ff", "#ff4500", "#ffffff", "#00ff00"],
        "hud_layout": {
            "score": {"x": 20, "y": 20, "align": "left"},
            "lives": {"x": 20, "y": 60, "align": "left"},
            "level": {"x": 800, "y": 20, "align": "right"},
            "boss_bar": {"x": 400, "y": 40, "align": "center"},
        },
        "typography": {
            "font_family": "Orbitron",
            "font_size": 20,
            "font_weight": "bold",
            "color": "#ffffff",
        },
        "asset_prompt": "Retro-futuristic spaceship, neon glow, dark space background",
    },
    "fantasy_rpg": {
        "palette": ["#1a0f2e", "#c9a227", "#8b4513", "#f5f5dc", "#2e8b57"],
        "hud_layout": {
            "health": {"x": 20, "y": 20, "align": "left"},
            "mana": {"x": 20, "y": 60, "align": "left"},
            "quest_log": {"x": 800, "y": 20, "align": "right"},
            "minimap": {"x": 800, "y": 60, "align": "right"},
        },
        "typography": {
            "font_family": "MedievalSharp",
            "font_size": 18,
            "font_weight": "normal",
            "color": "#f5f5dc",
        },
        "asset_prompt": "Medieval fantasy, magical aura, stone textures, glowing runes",
    },
    "cyberpunk": {
        "palette": ["#0d0221", "#00ffff", "#ff00ff", "#00ff00", "#ffffff"],
        "hud_layout": {
            "health": {"x": 20, "y": 20, "align": "left"},
            "credits": {"x": 800, "y": 20, "align": "right"},
            "hack_timer": {"x": 400, "y": 40, "align": "center"},
            "map": {"x": 800, "y": 60, "align": "right"},
        },
        "typography": {
            "font_family": "Share Tech Mono",
            "font_size": 22,
            "font_weight": "normal",
            "color": "#00ffff",
        },
        "asset_prompt": "Cyberpunk city, neon signs, rain, holograms, dark alleys",
    },
    "horror": {
        "palette": ["#0a0a0a", "#8b0000", "#4a4a4a", "#c0c0c0", "#2f4f4f"],
        "hud_layout": {
            "health": {"x": 20, "y": 20, "align": "left"},
            "sanity": {"x": 20, "y": 60, "align": "left"},
            "inventory": {"x": 800, "y": 20, "align": "right"},
            "flashlight": {"x": 400, "y": 40, "align": "center"},
        },
        "typography": {
            "font_family": "Creepster",
            "font_size": 24,
            "font_weight": "bold",
            "color": "#8b0000",
        },
        "asset_prompt": "Dark forest, fog, abandoned house, flickering lights, shadows",
    },
}

# Default fallback for unknown genres.
DEFAULT_DESIGN = {
    "palette": ["#000000", "#ffffff", "#808080", "#404040", "#c0c0c0"],
    "hud_layout": {
        "score": {"x": 20, "y": 20, "align": "left"},
        "health": {"x": 20, "y": 60, "align": "left"},
        "objective": {"x": 800, "y": 20, "align": "right"},
    },
    "typography": {
        "font_family": "Arial",
        "font_size": 16,
        "font_weight": "normal",
        "color": "#ffffff",
    },
    "asset_prompt": "Generic game asset, high detail, clean background",
}

# -----------------------------------------------------------------------------
# Public API
# -----------------------------------------------------------------------------

class DesignSubagent:
    """
    Generates design specifications for a given game genre.
    """

    def __init__(self, genre: Optional[str] = None) -> None:
        """
        Initialize with an optional genre.

        Args:
            genre: The game genre. Must be one of the known genres.
                   If None, defaults to 'space_shooter'.
        """
        self.genre = self._validate_genre(genre)

    @staticmethod
    def _validate_genre(genre: Optional[str]) -> str:
        """
        Validate the genre string.

        Args:
            genre: The genre to validate.

        Returns:
            The validated genre (lowercased).

        Raises:
            ValueError: If genre is not a string or not in the known set.
        """
        if genre is None:
            return "space_shooter"
        if not isinstance(genre, str):
            raise ValueError("Genre must be a string")
        genre = genre.strip().lower()
        if genre not in GENRE_DESIGNS:
            raise ValueError(
                f"Unknown genre '{genre}'. Available: {list(GENRE_DESIGNS.keys())}"
            )
        return genre

    def get_design(self) -> Dict[str, Any]:
        """
        Returns the full design specification for the current genre.

        Returns:
            A dict with keys: 'palette', 'hud_layout', 'typography', 'asset_prompt'.
        """
        return GENRE_DESIGNS.get(self.genre, DEFAULT_DESIGN)

    def get_palette(self) -> List[str]:
        """Returns the color palette (list of hex strings)."""
        return self.get_design()["palette"]

    def get_hud_layout(self) -> Dict[str, Dict[str, Any]]:
        """Returns the HUD layout dict (element -> position/alignment)."""
        return self.get_design()["hud_layout"]

    def get_typography(self) -> Dict[str, Any]:
        """Returns typography tokens (font family, size, weight, color)."""
        return self.get_design()["typography"]

    def get_asset_prompt(self) -> str:
        """Returns the asset prompt string."""
        return self.get_design()["asset_prompt"]

    def to_json(self) -> str:
        """
        Serialize the design specification to a JSON string.

        Returns:
            JSON string with the design spec.
        """
        return json.dumps(self.get_design(), indent=2)

    def __repr__(self) -> str:
        return f"DesignSubagent(genre='{self.genre}')"


# -----------------------------------------------------------------------------
# Convenience function
# -----------------------------------------------------------------------------

def generate_design(genre: Optional[str] = None) -> Dict[str, Any]:
    """
    Generate a design spec for a genre.

    Args:
        genre: The genre string. If None, defaults to 'space_shooter'.

    Returns:
        A dict with the design specification.
    """
    agent = DesignSubagent(genre)
    return agent.get_design()


# -----------------------------------------------------------------------------
# Usage example (commented out)
# -----------------------------------------------------------------------------
# if __name__ == "__main__":
#     # Example: generate a design for a space shooter
#     agent = DesignSubagent("space_shooter")
#     print(agent.get_palette())
#     print(agent.get_hud_layout())
#     print(agent.get_typography())
#     print(agent.get_asset_prompt())
#
#     # Example: use the convenience function
#     design = generate_design("cyberpunk")
#     print(design)
#
#     # Example: invalid genre raises ValueError
#     try:
#         DesignSubagent("unknown")
#     except ValueError as e:
#         print(f"Error: {e}")
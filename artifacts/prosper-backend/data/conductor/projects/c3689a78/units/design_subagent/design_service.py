"""
Design Subagent Service

Generates genre-aware color palette, HUD layout, typography, and asset prompts.
This module is the single source of truth for visual consistency across the
game project. It currently supports the 'multiplayer_platformer' genre.
"""

from typing import Dict, List, Union, Any
import json
import os


class DesignSubagent:
    """
    Generates design specifications for a given game genre.
    """

    # Supported genres and their design configurations.
    # Each genre defines a palette, HUD layout, typography, and asset prompts.
    _SUPPORTED_GENRES = {
        "multiplayer_platformer": {
            "palette": {
                "primary": "#4A90E2",       # sky blue
                "secondary": "#50E3C2",     # mint green
                "accent": "#F5A623",        # orange
                "background": "#1C1C1C",    # dark gray
                "foreground": "#FFFFFF",    # white
                "ui_background": "#2C2C2C", # slightly lighter dark
                "ui_foreground": "#E0E0E0", # light gray
                "success": "#27AE60",       # green
                "danger": "#E74C3C",        # red
                "warning": "#F1C40F",       # yellow
            },
            "hud_layout": {
                "health_bar": {"x": 0.02, "y": 0.02, "width": 0.2, "height": 0.05, "alignment": "top-left"},
                "coin_counter": {"x": 0.9, "y": 0.02, "width": 0.08, "height": 0.04, "alignment": "top-right"},
                "score": {"x": 0.8, "y": 0.02, "width": 0.08, "height": 0.04, "alignment": "top-right"},
                "minimap": {"x": 0.75, "y": 0.02, "width": 0.15, "height": 0.15, "alignment": "top-right"},
                "player_indicator": {"x": 0.5, "y": 0.5, "width": 0.01, "height": 0.01, "alignment": "center"},
            },
            "typography": {
                "font_family": "Press Start 2P",
                "title_size": 32,
                "subtitle_size": 24,
                "body_size": 16,
                "small_size": 12,
                "line_height": 1.4,
            },
            "asset_prompts": [
                "pixel art player character, running pose, vibrant colors, transparent background",
                "pixel art enemy slime, green, menacing, transparent background",
                "pixel art coin, gold, shiny, transparent background",
                "pixel art platform, grass top, dirt bottom, side view",
                "pixel art background, blue sky, clouds, distant mountains, parallax style",
                "pixel art health bar, red fill, dark border, UI element",
                "pixel art coin counter icon, gold circle with 'C', UI element",
                "pixel art score icon, star, yellow, UI element",
                "pixel art minimap, dark background with player dot, UI element",
            ],
        }
    }

    def __init__(self, genre: str = "multiplayer_platformer"):
        """
        Initialize the design subagent with a genre.

        Args:
            genre (str): Game genre identifier. Must be in _SUPPORTED_GENRES.

        Raises:
            ValueError: If genre is not supported.
        """
        self.genre = self._validate_genre(genre)
        self._config = self._SUPPORTED_GENRES[self.genre]

    def _validate_genre(self, genre: str) -> str:
        """
        Validate that the genre is supported.

        Args:
            genre (str): Genre name.

        Returns:
            str: The validated genre.

        Raises:
            ValueError: If genre not found.
        """
        if genre not in self._SUPPORTED_GENRES:
            supported = ", ".join(self._SUPPORTED_GENRES.keys())
            raise ValueError(f"Unsupported genre '{genre}'. Supported genres: {supported}")
        return genre

    def generate_palette(self) -> Dict[str, str]:
        """
        Return the color palette for the genre.

        Returns:
            dict: Mapping of color role to hex code.
        """
        return self._config["palette"].copy()

    def generate_hud_layout(self) -> Dict[str, Dict[str, Any]]:
        """
        Return the HUD layout positions and sizes.

        Returns:
            dict: Mapping of HUD element name to its layout parameters.
        """
        return self._config["hud_layout"].copy()

    def generate_typography(self) -> Dict[str, Any]:
        """
        Return the typography settings.

        Returns:
            dict: Font family, sizes, and line height.
        """
        return self._config["typography"].copy()

    def generate_asset_prompts(self) -> List[str]:
        """
        Return asset generation prompts.

        Returns:
            list: List of prompt strings for generating game assets.
        """
        return self._config["asset_prompts"].copy()

    def generate_full_spec(self) -> Dict[str, Any]:
        """
        Generate the complete design specification.

        Returns:
            dict: All design components combined.
        """
        return {
            "genre": self.genre,
            "palette": self.generate_palette(),
            "hud_layout": self.generate_hud_layout(),
            "typography": self.generate_typography(),
            "asset_prompts": self.generate_asset_prompts(),
        }


def generate_design_spec(genre: str = "multiplayer_platformer") -> Dict[str, Any]:
    """
    Convenience function to generate a design spec without instantiating the class.

    Args:
        genre (str): Game genre.

    Returns:
        dict: Complete design specification.
    """
    agent = DesignSubagent(genre)
    return agent.generate_full_spec()


# ------------------------------------------------------------------------------
# Usage example (commented out)
# ------------------------------------------------------------------------------
# from design_service import generate_design_spec
# spec = generate_design_spec()
# print(json.dumps(spec, indent=2))


if __name__ == "__main__":
    # Simple CLI demonstration
    import sys

    genre = "multiplayer_platformer"
    if len(sys.argv) > 1:
        genre = sys.argv[1]

    try:
        spec = generate_design_spec(genre)
        print(json.dumps(spec, indent=2))
    except ValueError as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)
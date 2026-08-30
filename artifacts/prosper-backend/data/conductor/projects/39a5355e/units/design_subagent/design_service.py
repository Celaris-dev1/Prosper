"""
Design Subagent Service

Provides genre-aware design specifications for the Neon Platformer v3 project:
color palette, typography, HUD layout, and asset prompts.
This service is consumed by downstream systems (rendering, UI, asset pipeline).

Usage:
    from design_service import DesignSystem
    ds = DesignSystem()
    spec = ds.get_full_spec()
"""

from typing import Dict, List, Any, Optional
import json


class DesignSystem:
    """
    Central design system for the Neon Platformer.
    All design tokens are defined here and can be fetched as a dictionary.
    """

    def __init__(self, genre: str = "neon_platformer") -> None:
        """
        Initialize the design system.

        Args:
            genre (str): Genre identifier. Currently only 'neon_platformer' is supported.

        Raises:
            ValueError: If an unsupported genre is provided.
        """
        self.genre = genre
        if genre != "neon_platformer":
            raise ValueError(f"Unsupported genre: {genre}. Only 'neon_platformer' is available.")

        self._palette = self._build_palette()
        self._typography = self._build_typography()
        self._hud_layout = self._build_hud_layout()
        self._asset_prompts = self._build_asset_prompts()

    def _build_palette(self) -> Dict[str, str]:
        """Define the neon color palette."""
        return {
            "background_dark": "#0a0a1a",
            "background_mid": "#1a1a3a",
            "background_light": "#2a2a5a",
            "primary": "#ff00ff",      # Neon magenta
            "secondary": "#00ffff",    # Cyan
            "accent": "#ffff00",       # Yellow
            "player": "#ffffff",       # White for contrast
            "enemy": "#ff4444",        # Red
            "gem": "#00ff88",          # Green
            "flag": "#ffaa00",         # Orange
            "platform": "#4a4a8a",     # Muted blue
            "text_primary": "#ffffff",
            "text_secondary": "#cccccc",
        }

    def _build_typography(self) -> Dict[str, Dict[str, Any]]:
        """Define typography for HUD and UI elements."""
        return {
            "font_family": "Orbitron",  # Futuristic, geometric
            "sizes": {
                "hud_score": 24,
                "hud_health": 20,
                "hud_gems": 18,
                "menu_title": 48,
                "menu_subtitle": 24,
                "button": 20,
                "dialogue": 16,
            },
            "weights": {
                "regular": 400,
                "bold": 700,
            }
        }

    def _build_hud_layout(self) -> Dict[str, Dict[str, Any]]:
        """
        Define HUD element positions (relative to screen size, 0.0–1.0).
        All coordinates are normalized (x, y) from top-left.
        """
        return {
            "score": {"x": 0.02, "y": 0.02, "align": "left", "valign": "top"},
            "health": {"x": 0.02, "y": 0.08, "align": "left", "valign": "top"},
            "gems": {"x": 0.98, "y": 0.02, "align": "right", "valign": "top"},
            "timer": {"x": 0.5, "y": 0.02, "align": "center", "valign": "top"},
        }

    def _build_asset_prompts(self) -> Dict[str, str]:
        """Provide detailed prompts for generating game assets (for art pipeline)."""
        return {
            "player": "A small square robot with glowing cyan eyes, white body, running animation, side view, neon outline, dark background",
            "enemy": "A spiky red orb with a menacing eye, floating, side view, neon glow, dark background",
            "gem": "A glowing green diamond, transparent, sparkle effect, side view",
            "flag": "A tall flag with a yellow pennant on a metallic pole, checkered pattern, side view",
            "platform": "A rectangular neon blue platform with glowing edges, metallic texture",
            "background_layer1": "Distant city skyline in dark purple silhouette, parallax effect",
            "background_layer2": "Mid-ground mountains with neon cyan outlines, parallax effect",
            "background_layer3": "Foreground trees and rocks in dark blue with magenta highlights, parallax effect",
        }

    def get_palette(self) -> Dict[str, str]:
        """Return the color palette."""
        return self._palette.copy()

    def get_typography(self) -> Dict[str, Any]:
        """Return the typography spec."""
        return self._typography.copy()

    def get_hud_layout(self) -> Dict[str, Any]:
        """Return the HUD layout spec."""
        return self._hud_layout.copy()

    def get_asset_prompts(self) -> Dict[str, str]:
        """Return asset prompts."""
        return self._asset_prompts.copy()

    def get_full_spec(self) -> Dict[str, Any]:
        """
        Return the complete design specification as a dictionary.

        Returns:
            dict: Contains palette, typography, hud_layout, asset_prompts, and genre.
        """
        return {
            "genre": self.genre,
            "palette": self._palette,
            "typography": self._typography,
            "hud_layout": self._hud_layout,
            "asset_prompts": self._asset_prompts,
        }

    def to_json(self) -> str:
        """Return the full spec as a JSON string."""
        return json.dumps(self.get_full_spec(), indent=2)


# Example usage
if __name__ == "__main__":
    # Create a design system instance
    ds = DesignSystem()
    # Print full spec as JSON
    print(ds.to_json())
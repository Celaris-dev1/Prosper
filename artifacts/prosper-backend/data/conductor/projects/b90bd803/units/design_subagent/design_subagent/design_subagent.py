"""
Design Subagent Service.

Provides genre-aware design specifications (color palette, HUD layout, typography,
asset prompts) for the Snake Micro game. Consumed by downstream rendering and
asset generation systems.
"""

from typing import Dict, List, Any
import logging

logger = logging.getLogger(__name__)


class DesignSubagent:
    """
    Service that returns design specifications based on a visual genre.

    Supported genres: 'classic', 'neon', 'retro', 'minimal'.
    Any other input raises ValueError.
    """

    # Static design definitions. In a production environment these could be
    # loaded from a config file or database; here we keep them in code for
    # simplicity and testability.
    _PALETTES: Dict[str, Dict[str, str]] = {
        "classic": {
            "background": "#1a1a2e",
            "snake_head": "#0f3460",
            "snake_body": "#16213e",
            "food": "#e94560",
            "text": "#eaeaea",
            "accent": "#f5a623",
        },
        "neon": {
            "background": "#0d0d0d",
            "snake_head": "#ff00ff",
            "snake_body": "#00ffff",
            "food": "#ffff00",
            "text": "#ffffff",
            "accent": "#ff6ec7",
        },
        "retro": {
            "background": "#2d2d2d",
            "snake_head": "#8b0000",
            "snake_body": "#556b2f",
            "food": "#ffd700",
            "text": "#f0e68c",
            "accent": "#cd853f",
        },
        "minimal": {
            "background": "#f5f5f5",
            "snake_head": "#333333",
            "snake_body": "#555555",
            "food": "#e74c3c",
            "text": "#2c3e50",
            "accent": "#3498db",
        },
    }

    _HUD_LAYOUTS: Dict[str, Dict[str, Any]] = {
        "classic": {
            "score_position": "top-left",
            "score_font_size": 24,
            "score_color": "#eaeaea",
            "board_border": 2,
            "cell_padding": 1,
        },
        "neon": {
            "score_position": "top-center",
            "score_font_size": 28,
            "score_color": "#ffffff",
            "board_border": 3,
            "cell_padding": 2,
        },
        "retro": {
            "score_position": "top-right",
            "score_font_size": 20,
            "score_color": "#f0e68c",
            "board_border": 4,
            "cell_padding": 0,
        },
        "minimal": {
            "score_position": "top-left",
            "score_font_size": 18,
            "score_color": "#2c3e50",
            "board_border": 1,
            "cell_padding": 1,
        },
    }

    _TYPOGRAPHIES: Dict[str, Dict[str, str]] = {
        "classic": {
            "font_family": "Arial, sans-serif",
            "font_weight": "bold",
            "letter_spacing": "1px",
        },
        "neon": {
            "font_family": "'Courier New', monospace",
            "font_weight": "bold",
            "letter_spacing": "2px",
        },
        "retro": {
            "font_family": "'Press Start 2P', cursive",
            "font_weight": "normal",
            "letter_spacing": "0px",
        },
        "minimal": {
            "font_family": "'Helvetica Neue', Helvetica, Arial, sans-serif",
            "font_weight": "normal",
            "letter_spacing": "0.5px",
        },
    }

    _ASSET_PROMPTS: Dict[str, List[str]] = {
        "classic": [
            "16x16 pixel art snake head facing right, dark blue body, simple eyes",
            "16x16 pixel art food item, red apple, glossy highlight",
            "Game over screen background, dark navy with subtle grid",
        ],
        "neon": [
            "16x16 neon magenta snake head with glowing cyan eyes, black background",
            "16x16 neon yellow food orb with pulsing glow effect",
            "Game over screen with neon border and flickering text effect",
        ],
        "retro": [
            "8-bit style snake head, brown and green, retro console palette",
            "8-bit style food, golden pixel mushroom",
            "Game over screen with scanline effect and CRT border",
        ],
        "minimal": [
            "Simple flat design snake head, grey with rounded corners",
            "Simple red circle food, flat design",
            "Game over screen with white background and thin black text",
        ],
    }

    def __init__(self) -> None:
        """Initialize the subagent with default genre."""
        self._genre = "classic"

    @property
    def genre(self) -> str:
        """Get current genre."""
        return self._genre

    @genre.setter
    def genre(self, value: str) -> None:
        """Set genre with validation."""
        self._validate_genre(value)
        self._genre = value

    @staticmethod
    def _validate_genre(genre: str) -> None:
        """Validate that a genre is supported."""
        if not isinstance(genre, str):
            raise TypeError("Genre must be a string")
        if genre.lower() not in DesignSubagent._PALETTES:
            raise ValueError(f"Unsupported genre: {genre}. Supported: {list(DesignSubagent._PALETTES.keys())}")

    def get_palette(self, genre: str | None = None) -> Dict[str, str]:
        """
        Return the color palette for the specified genre (or current genre if None).

        Args:
            genre: Optional genre name. Falls back to current genre if omitted.

        Returns:
            Dictionary with keys: background, snake_head, snake_body, food, text, accent.

        Raises:
            ValueError: If genre is unsupported.
            TypeError: If genre is not a string.
        """
        genre = genre or self._genre
        self._validate_genre(genre)
        return self._PALETTES[genre.lower()].copy()

    def get_hud_layout(self, genre: str | None = None) -> Dict[str, Any]:
        """
        Return HUD layout specifications for the genre.

        Args:
            genre: Optional genre name.

        Returns:
            Dictionary with score position, font size, colors, and board styling.

        Raises:
            ValueError: If genre is unsupported.
        """
        genre = genre or self._genre
        self._validate_genre(genre)
        return self._HUD_LAYOUTS[genre.lower()].copy()

    def get_typography(self, genre: str | None = None) -> Dict[str, str]:
        """
        Return typography specifications for the genre.

        Args:
            genre: Optional genre name.

        Returns:
            Dictionary with font family, weight, and letter spacing.

        Raises:
            ValueError: If genre is unsupported.
        """
        genre = genre or self._genre
        self._validate_genre(genre)
        return self._TYPOGRAPHIES[genre.lower()].copy()

    def get_asset_prompts(self, genre: str | None = None) -> List[str]:
        """
        Return asset generation prompts for the genre.

        Args:
            genre: Optional genre name.

        Returns:
            List of prompt strings for generating game assets.

        Raises:
            ValueError: If genre is unsupported.
        """
        genre = genre or self._genre
        self._validate_genre(genre)
        return self._ASSET_PROMPTS[genre.lower()].copy()

    def get_all_design(self, genre: str | None = None) -> Dict[str, Any]:
        """
        Return complete design specification for a genre.

        Args:
            genre: Optional genre name.

        Returns:
            Dictionary with palette, HUD, typography, and asset prompts.

        Raises:
            ValueError: If genre is unsupported.
        """
        genre = genre or self._genre
        self._validate_genre(genre)
        return {
            "palette": self.get_palette(genre),
            "hud_layout": self.get_hud_layout(genre),
            "typography": self.get_typography(genre),
            "asset_prompts": self.get_asset_prompts(genre),
        }


# Usage example:
if __name__ == "__main__":
    sub = DesignSubagent()
    sub.genre = "neon"
    design = sub.get_all_design()
    print(design)
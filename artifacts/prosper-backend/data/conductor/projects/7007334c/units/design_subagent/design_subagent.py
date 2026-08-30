"""
Design Subagent for Neon Platformer.

Provides genre-aware design recommendations:
- Color palettes
- HUD layout
- Typography
- Asset generation prompts

All outputs are deterministic and validated.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, asdict
from typing import Dict, List, Optional, Union


# ------------------------------------------------------------
# Data structures
# ------------------------------------------------------------

@dataclass(frozen=True)
class ColorPalette:
    """A set of named colors used across the game."""
    primary: str
    secondary: str
    accent: str
    background: str
    foreground: str
    danger: str
    success: str

    def to_dict(self) -> Dict[str, str]:
        return asdict(self)


@dataclass(frozen=True)
class HUDLayout:
    """Layout metrics for the heads-up display."""
    score_position: tuple[int, int]
    lives_position: tuple[int, int]
    gem_counter_position: tuple[int, int]
    font_size: int
    padding: int

    def to_dict(self) -> Dict[str, object]:
        return asdict(self)


@dataclass(frozen=True)
class Typography:
    """Font family and style recommendations."""
    font_family: str
    heading_size: int
    body_size: int
    hud_size: int
    weight: str
    letter_spacing: float

    def to_dict(self) -> Dict[str, object]:
        return asdict(self)


# ------------------------------------------------------------
# Service implementation
# ------------------------------------------------------------

class DesignSubagent:
    """
    Provides design recommendations for a Neon Platformer.
    """

    # Predefined palettes for common genres
    _PALETTES = {
        "neon_platformer": {
            "primary": "#00FFFF",
            "secondary": "#FF00FF",
            "accent": "#FFFF00",
            "background": "#0A0A1A",
            "foreground": "#F0F0F0",
            "danger": "#FF0040",
            "success": "#00FF80",
        },
        "retro_platformer": {
            "primary": "#FF6B00",
            "secondary": "#00BFFF",
            "accent": "#FFD700",
            "background": "#2B2B2B",
            "foreground": "#FFFFFF",
            "danger": "#FF0000",
            "success": "#32CD32",
        },
        "dark_souls": {
            "primary": "#8B0000",
            "secondary": "#4B0082",
            "accent": "#C0C0C0",
            "background": "#1A1A1A",
            "foreground": "#E0E0E0",
            "danger": "#B22222",
            "success": "#228B22",
        },
    }

    # Font families by mood
    _FONT_FAMILIES = {
        "futuristic": "Orbitron, sans-serif",
        "classic": "Press Start 2P, monospace",
        "minimal": "Roboto, sans-serif",
    }

    # Mood → font family mapping
    _MOOD_TO_FONT = {
        "neon": "futuristic",
        "retro": "classic",
        "dark": "minimal",
    }

    # Default values for unknown inputs
    _DEFAULT_PALETTE = {
        "primary": "#FFFFFF",
        "secondary": "#AAAAAA",
        "accent": "#FFAA00",
        "background": "#000000",
        "foreground": "#FFFFFF",
        "danger": "#FF0000",
        "success": "#00FF00",
    }

    _DEFAULT_FONT_FAMILY = "Roboto, sans-serif"

    def __init__(self) -> None:
        # No internal state needed; stateless service
        pass

    # --------------------------------------------------------
    # Public API
    # --------------------------------------------------------

    def get_color_palette(self, genre: str = "neon_platformer", mood: Optional[str] = None) -> ColorPalette:
        """
        Return a color palette for the given genre.

        Args:
            genre: Game genre (e.g., "neon_platformer", "retro_platformer").
            mood: Optional modifier (e.g., "dark", "vibrant"). Currently unused.

        Returns:
            ColorPalette dataclass.

        Raises:
            TypeError: If genre is not a string.
            ValueError: If genre is not recognized.
        """
        if not isinstance(genre, str):
            raise TypeError("genre must be a string")
        genre_key = genre.strip().lower()
        if genre_key not in self._PALETTES:
            # Fallback to default palette and issue warning?
            # For deterministic behavior, we use a default palette.
            # We'll also allow a custom palette if the user passes a dict? No, keep strict.
            # We'll raise ValueError to enforce known genres.
            raise ValueError(f"Unknown genre: '{genre}'. Available: {list(self._PALETTES.keys())}")
        return ColorPalette(**self._PALETTES[genre_key])

    def get_hud_layout(self, screen_width: int, screen_height: int) -> HUDLayout:
        """
        Compute HUD layout based on screen dimensions.

        Args:
            screen_width: Width in pixels.
            screen_height: Height in pixels.

        Returns:
            HUDLayout dataclass.

        Raises:
            TypeError: If dimensions are not ints.
            ValueError: If dimensions are non-positive.
        """
        if not isinstance(screen_width, int) or not isinstance(screen_height, int):
            raise TypeError("screen dimensions must be integers")
        if screen_width <= 0 or screen_height <= 0:
            raise ValueError("screen dimensions must be positive")

        # Basic responsive layout: positions are relative to screen size
        padding = max(10, int(min(screen_width, screen_height) * 0.05))
        font_size = max(12, int(min(screen_width, screen_height) * 0.03))

        # Score at top-left, lives at top-right, gem counter below score
        score_pos = (padding, padding)
        gem_pos = (padding, padding + font_size + 5)
        lives_pos = (screen_width - padding - 50, padding)

        return HUDLayout(
            score_position=score_pos,
            lives_position=lives_pos,
            gem_counter_position=gem_pos,
            font_size=font_size,
            padding=padding,
        )

    def get_typography(self, mood: str = "neon") -> Typography:
        """
        Return typography recommendations based on mood.

        Args:
            mood: Aesthetic mood ("neon", "retro", "dark").

        Returns:
            Typography dataclass.

        Raises:
            TypeError: If mood is not a string.
            ValueError: If mood is not recognized.
        """
        if not isinstance(mood, str):
            raise TypeError("mood must be a string")
        mood_key = mood.strip().lower()
        if mood_key not in self._MOOD_TO_FONT:
            raise ValueError(f"Unknown mood: '{mood}'. Available: {list(self._MOOD_TO_FONT.keys())}")

        font_key = self._MOOD_TO_FONT[mood_key]
        font_family = self._FONT_FAMILIES[font_key]

        # Sizes can be tuned; here we use fixed values for consistency
        return Typography(
            font_family=font_family,
            heading_size=48,
            body_size=18,
            hud_size=14,
            weight="bold" if mood_key == "neon" else "normal",
            letter_spacing=0.05 if mood_key == "neon" else 0.0,
        )

    def generate_asset_prompts(self, character: str, environment: str, style: str = "neon") -> List[str]:
        """
        Generate prompts for AI asset generation.

        Args:
            character: Description of the main character.
            environment: Description of the game environment.
            style: Visual style (e.g., "neon", "pixel", "minimal").

        Returns:
            List of prompt strings.

        Raises:
            TypeError: If inputs are not strings.
        """
        if not all(isinstance(x, str) for x in (character, environment, style)):
            raise TypeError("character, environment, and style must be strings")

        # Sanitize inputs: remove newlines, trim, collapse spaces
        clean = lambda s: re.sub(r'\s+', ' ', s.strip())

        character_c = clean(character)
        environment_c = clean(environment)
        style_c = clean(style)

        if not character_c or not environment_c or not style_c:
            raise ValueError("Inputs cannot be empty after sanitization")

        prompts = [
            f"Create a {style_c} game sprite for the character: {character_c}.",
            f"Design a {style_c} background for the environment: {environment_c}.",
            f"Generate a {style_c} platform tile set for {environment_c}.",
            f"Produce a {style_c} collectible gem icon.",
            f"Create a {style_c} enemy sprite for {environment_c}.",
        ]
        return prompts


# ------------------------------------------------------------
# Usage example
# ------------------------------------------------------------

if __name__ == "__main__":
    agent = DesignSubagent()

    # Palette
    palette = agent.get_color_palette("neon_platformer")
    print("Palette:", palette.to_dict())

    # HUD
    hud = agent.get_hud_layout(1920, 1080)
    print("HUD:", hud.to_dict())

    # Typography
    typo = agent.get_typography("neon")
    print("Typography:", typo.to_dict())

    # Asset prompts
    prompts = agent.generate_asset_prompts(
        character="cyber ninja",
        environment="glowing city rooftops",
        style="neon"
    )
    print("Prompts:")
    for p in prompts:
        print(" -", p)
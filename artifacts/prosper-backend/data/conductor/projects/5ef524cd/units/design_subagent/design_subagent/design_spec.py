"""Design specification service for the space MMO.

Provides static design data (colors, typography, HUD layout) and
dynamic asset prompt generation for AI image generation.
"""

from __future__ import annotations

from typing import Dict, List, Optional, Union

# ---------------------------------------------------------------------------
# Static design data
# ---------------------------------------------------------------------------

# Faction color palettes (RGB tuples)
FACTION_PALETTES: Dict[str, Dict[str, tuple]] = {
    "terran": {
        "primary": (0, 102, 204),
        "secondary": (0, 153, 255),
        "accent": (255, 204, 0),
        "background": (10, 10, 20),
        "text": (255, 255, 255),
    },
    "cryonid": {
        "primary": (0, 255, 255),
        "secondary": (0, 204, 204),
        "accent": (255, 0, 255),
        "background": (5, 5, 15),
        "text": (200, 255, 255),
    },
    "voidborn": {
        "primary": (128, 0, 128),
        "secondary": (75, 0, 130),
        "accent": (255, 0, 0),
        "background": (0, 0, 0),
        "text": (255, 255, 255),
    },
    "neutral": {
        "primary": (128, 128, 128),
        "secondary": (192, 192, 192),
        "accent": (255, 255, 255),
        "background": (20, 20, 20),
        "text": (255, 255, 255),
    },
}

# Typography specifications
TYPOGRAPHY: Dict[str, Dict[str, Union[str, int]]] = {
    "font_family": "Orbitron, sans-serif",
    "font_sizes": {
        "h1": 48,
        "h2": 36,
        "h3": 24,
        "body": 16,
        "caption": 12,
    },
    "font_weights": {
        "normal": 400,
        "bold": 700,
    },
    "line_height": 1.5,
}

# HUD layout specifications (relative positions, sizes)
HUD_LAYOUT: Dict[str, Dict[str, Union[str, float]]] = {
    "health_bar": {
        "position": "bottom-left",
        "width": 0.2,
        "height": 0.02,
        "color": "green",
    },
    "shield_bar": {
        "position": "bottom-left",
        "width": 0.2,
        "height": 0.02,
        "color": "blue",
        "offset_y": 0.03,
    },
    "minimap": {
        "position": "top-right",
        "width": 0.15,
        "height": 0.15,
        "border": "white",
    },
    "chat": {
        "position": "bottom-right",
        "width": 0.3,
        "height": 0.2,
        "background": "rgba(0,0,0,0.5)",
    },
    "target_info": {
        "position": "top-center",
        "width": 0.2,
        "height": 0.05,
    },
    "inventory": {
        "position": "right-center",
        "width": 0.1,
        "height": 0.3,
    },
}

# Allowed ship types and factions for asset prompts
ALLOWED_SHIP_TYPES = ["fighter", "freighter", "battleship", "scout", "miner"]
ALLOWED_FACTIONS = list(FACTION_PALETTES.keys())
ALLOWED_ENVIRONMENTS = ["deep_space", "nebula", "asteroid_field", "planet_orbit", "station"]

# ---------------------------------------------------------------------------
# Core class
# ---------------------------------------------------------------------------

class DesignSpec:
    """Encapsulates all design specifications for the game."""

    def __init__(self) -> None:
        self.faction_palettes = FACTION_PALETTES
        self.typography = TYPOGRAPHY
        self.hud_layout = HUD_LAYOUT

    def get_palette(self, faction: Optional[str] = None) -> Dict[str, tuple]:
        """Return color palette for a faction, or all palettes if faction is None."""
        if faction is None:
            return self.faction_palettes
        if faction not in self.faction_palettes:
            raise ValueError(f"Unknown faction: {faction}. Allowed: {ALLOWED_FACTIONS}")
        return self.faction_palettes[faction]

    def get_typography(self) -> Dict[str, Dict[str, Union[str, int]]]:
        """Return typography specifications."""
        return self.typography

    def get_hud_layout(self) -> Dict[str, Dict[str, Union[str, float]]]:
        """Return HUD layout specifications."""
        return self.hud_layout

    def generate_asset_prompt(
        self,
        ship_type: str,
        faction: str,
        environment: Optional[str] = None,
    ) -> str:
        """Generate a detailed prompt for AI image generation.

        Args:
            ship_type: Type of ship (must be in ALLOWED_SHIP_TYPES).
            faction: Faction name (must be in ALLOWED_FACTIONS).
            environment: Optional environment (must be in ALLOWED_ENVIRONMENTS).

        Returns:
            A prompt string suitable for image generation.

        Raises:
            ValueError: If any input is invalid.
        """
        # Validate inputs
        if ship_type not in ALLOWED_SHIP_TYPES:
            raise ValueError(
                f"Invalid ship_type '{ship_type}'. Allowed: {ALLOWED_SHIP_TYPES}"
            )
        if faction not in ALLOWED_FACTIONS:
            raise ValueError(
                f"Invalid faction '{faction}'. Allowed: {ALLOWED_FACTIONS}"
            )
        if environment is not None and environment not in ALLOWED_ENVIRONMENTS:
            raise ValueError(
                f"Invalid environment '{environment}'. Allowed: {ALLOWED_ENVIRONMENTS}"
            )

        palette = self.faction_palettes[faction]
        primary = palette["primary"]
        secondary = palette["secondary"]
        accent = palette["accent"]

        # Build prompt
        prompt = (
            f"High-quality sci-fi concept art of a {ship_type} ship "
            f"belonging to the {faction} faction. "
            f"Primary color RGB{primary}, secondary RGB{secondary}, accent RGB{accent}. "
            f"Style: realistic, detailed, cinematic lighting."
        )
        if environment:
            prompt += f" Environment: {environment.replace('_', ' ')}."
        else:
            prompt += " Environment: deep space."

        return prompt


# ---------------------------------------------------------------------------
# Module-level convenience functions
# ---------------------------------------------------------------------------

_design_spec = DesignSpec()


def get_design_spec() -> Dict[str, Dict]:
    """Return the full design specification as a dictionary."""
    return {
        "faction_palettes": _design_spec.faction_palettes,
        "typography": _design_spec.typography,
        "hud_layout": _design_spec.hud_layout,
    }


def get_color_palette(faction: Optional[str] = None) -> Dict[str, tuple]:
    """Get color palette(s)."""
    return _design_spec.get_palette(faction)


def get_typography() -> Dict[str, Dict[str, Union[str, int]]]:
    """Get typography specifications."""
    return _design_spec.get_typography()


def get_hud_layout() -> Dict[str, Dict[str, Union[str, float]]]:
    """Get HUD layout specifications."""
    return _design_spec.get_hud_layout()


def generate_asset_prompt(
    ship_type: str,
    faction: str,
    environment: Optional[str] = None,
) -> str:
    """Generate an asset prompt (delegates to DesignSpec)."""
    return _design_spec.generate_asset_prompt(ship_type, faction, environment)
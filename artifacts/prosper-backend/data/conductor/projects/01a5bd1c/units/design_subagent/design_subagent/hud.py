"""
HUD layout specification for a given genre.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional


@dataclass(frozen=True)
class HUDComponent:
    """A single HUD element."""
    name: str
    x: float  # relative position (0.0 to 1.0)
    y: float
    width: float
    height: float
    alignment: str  # "left", "right", "center", "top", "bottom"
    visible: bool = True

    def to_dict(self) -> Dict:
        return {
            "name": self.name,
            "x": self.x,
            "y": self.y,
            "width": self.width,
            "height": self.height,
            "alignment": self.alignment,
            "visible": self.visible,
        }


@dataclass(frozen=True)
class HUDLayout:
    """Complete HUD layout for a genre."""
    genre: str
    components: List[HUDComponent] = field(default_factory=list)

    def generate(self) -> Dict[str, object]:
        """Return the HUD layout as a dictionary."""
        return {
            "genre": self.genre,
            "components": [c.to_dict() for c in self.components],
        }


# Predefined HUD layouts per genre.
# Coordinates are relative to screen size (0-1).
_GENRE_HUD_LAYOUTS: Dict[str, List[HUDComponent]] = {
    "fantasy": [
        HUDComponent("health_bar", 0.02, 0.02, 0.2, 0.05, "left"),
        HUDComponent("mana_bar", 0.02, 0.08, 0.2, 0.05, "left"),
        HUDComponent("inventory", 0.75, 0.02, 0.23, 0.2, "right"),
        HUDComponent("minimap", 0.75, 0.75, 0.23, 0.23, "right"),
        HUDComponent("chat", 0.02, 0.75, 0.3, 0.23, "left"),
    ],
    "sci-fi": [
        HUDComponent("shield_bar", 0.02, 0.02, 0.15, 0.04, "left"),
        HUDComponent("health_bar", 0.02, 0.07, 0.15, 0.04, "left"),
        HUDComponent("ammo", 0.75, 0.02, 0.23, 0.1, "right"),
        HUDComponent("radar", 0.75, 0.75, 0.23, 0.23, "right"),
        HUDComponent("chat", 0.02, 0.75, 0.3, 0.23, "left"),
    ],
    "horror": [
        HUDComponent("health_bar", 0.02, 0.02, 0.2, 0.05, "left"),
        HUDComponent("stamina", 0.02, 0.08, 0.2, 0.05, "left"),
        HUDComponent("inventory", 0.75, 0.02, 0.23, 0.2, "right"),
        HUDComponent("map", 0.75, 0.75, 0.23, 0.23, "right"),
        HUDComponent("chat", 0.02, 0.75, 0.3, 0.23, "left"),
    ],
    "cyberpunk": [
        HUDComponent("health_bar", 0.02, 0.02, 0.18, 0.04, "left"),
        HUDComponent("energy", 0.02, 0.07, 0.18, 0.04, "left"),
        HUDComponent("hack_tool", 0.75, 0.02, 0.23, 0.15, "right"),
        HUDComponent("minimap", 0.75, 0.75, 0.23, 0.23, "right"),
        HUDComponent("chat", 0.02, 0.75, 0.3, 0.23, "left"),
    ],
    "post-apocalyptic": [
        HUDComponent("health_bar", 0.02, 0.02, 0.2, 0.05, "left"),
        HUDComponent("radiation", 0.02, 0.08, 0.2, 0.05, "left"),
        HUDComponent("inventory", 0.75, 0.02, 0.23, 0.2, "right"),
        HUDComponent("map", 0.75, 0.75, 0.23, 0.23, "right"),
        HUDComponent("chat", 0.02, 0.75, 0.3, 0.23, "left"),
    ],
}


class HUDLayout:
    """
    Generates a HUD layout for a given genre.
    """

    SUPPORTED_GENRES = set(_GENRE_HUD_LAYOUTS.keys())

    def __init__(self, genre: str = "fantasy"):
        self.genre = self._validate_genre(genre)

    def _validate_genre(self, genre: str) -> str:
        if not isinstance(genre, str):
            raise TypeError("genre must be a string")
        genre = genre.strip().lower()
        if genre not in self.SUPPORTED_GENRES:
            raise ValueError(
                f"Unsupported genre '{genre}'. Supported: {sorted(self.SUPPORTED_GENRES)}"
            )
        return genre

    def generate(self) -> Dict[str, object]:
        """Return the HUD layout as a dictionary."""
        return {
            "genre": self.genre,
            "components": [c.to_dict() for c in _GENRE_HUD_LAYOUTS[self.genre]],
        }
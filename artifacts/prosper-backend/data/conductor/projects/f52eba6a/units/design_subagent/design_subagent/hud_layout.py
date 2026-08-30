"""
HUD layout definitions for Storm Riders.
Describes positions and sizes of UI elements for an isometric action RPG.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple


@dataclass(frozen=True)
class HUDElement:
    """A single HUD element with its screen-space placement."""
    name: str
    position: Tuple[float, float]  # normalized (0.0–1.0) coordinates
    size: Tuple[float, float]      # normalized width/height
    anchor: str = "center"         # 'center', 'top-left', 'top-right', 'bottom-left', 'bottom-right'
    visible: bool = True


@dataclass(frozen=True)
class HUDLayout:
    """Complete HUD layout for a genre."""
    genre: str
    elements: List[HUDElement] = field(default_factory=list)

    def __post_init__(self) -> None:
        """Validate that all positions and sizes are within [0,1]."""
        for elem in self.elements:
            for coord in elem.position + elem.size:
                if not 0.0 <= coord <= 1.0:
                    raise ValueError(f"Coordinate out of range in element '{elem.name}': {coord}")


# Predefined HUD layouts per genre.
_HUD_LAYOUTS: Dict[str, HUDLayout] = {
    "cyberpunk": HUDLayout(
        genre="cyberpunk",
        elements=[
            HUDElement("health_bar", (0.05, 0.05), (0.2, 0.03), "top-left"),
            HUDElement("shield_bar", (0.05, 0.09), (0.2, 0.03), "top-left"),
            HUDElement("ammo_counter", (0.85, 0.05), (0.1, 0.04), "top-right"),
            HUDElement("minimap", (0.85, 0.15), (0.12, 0.12), "top-right"),
            HUDElement("objective_marker", (0.5, 0.1), (0.2, 0.05), "top-center"),
            HUDElement("ability_icons", (0.5, 0.9), (0.3, 0.08), "bottom-center"),
            HUDElement("vehicle_status", (0.05, 0.9), (0.15, 0.05), "bottom-left"),
        ],
    ),
    "post_apocalyptic": HUDLayout(
        genre="post_apocalyptic",
        elements=[
            HUDElement("health_bar", (0.05, 0.05), (0.18, 0.03), "top-left"),
            HUDElement("stamina_bar", (0.05, 0.09), (0.18, 0.03), "top-left"),
            HUDElement("ammo_counter", (0.85, 0.05), (0.1, 0.04), "top-right"),
            HUDElement("compass", (0.5, 0.05), (0.2, 0.03), "top-center"),
            HUDElement("objective_marker", (0.5, 0.12), (0.2, 0.05), "top-center"),
            HUDElement("ability_icons", (0.5, 0.9), (0.3, 0.08), "bottom-center"),
            HUDElement("vehicle_status", (0.05, 0.9), (0.15, 0.05), "bottom-left"),
        ],
    ),
    "neon_noir": HUDLayout(
        genre="neon_noir",
        elements=[
            HUDElement("health_bar", (0.05, 0.05), (0.2, 0.03), "top-left"),
            HUDElement("shield_bar", (0.05, 0.09), (0.2, 0.03), "top-left"),
            HUDElement("ammo_counter", (0.85, 0.05), (0.1, 0.04), "top-right"),
            HUDElement("minimap", (0.85, 0.15), (0.12, 0.12), "top-right"),
            HUDElement("objective_marker", (0.5, 0.1), (0.2, 0.05), "top-center"),
            HUDElement("ability_icons", (0.5, 0.9), (0.3, 0.08), "bottom-center"),
            HUDElement("vehicle_status", (0.05, 0.9), (0.15, 0.05), "bottom-left"),
        ],
    ),
    "industrial": HUDLayout(
        genre="industrial",
        elements=[
            HUDElement("health_bar", (0.05, 0.05), (0.2, 0.03), "top-left"),
            HUDElement("armor_bar", (0.05, 0.09), (0.2, 0.03), "top-left"),
            HUDElement("ammo_counter", (0.85, 0.05), (0.1, 0.04), "top-right"),
            HUDElement("radar", (0.85, 0.15), (0.12, 0.12), "top-right"),
            HUDElement("objective_marker", (0.5, 0.1), (0.2, 0.05), "top-center"),
            HUDElement("ability_icons", (0.5, 0.9), (0.3, 0.08), "bottom-center"),
            HUDElement("vehicle_status", (0.05, 0.9), (0.15, 0.05), "bottom-left"),
        ],
    ),
}


def get_hud_layout(genre: str) -> HUDLayout:
    """
    Return HUD layout for the given genre.

    Args:
        genre: One of 'cyberpunk', 'post_apocalyptic', 'neon_noir', 'industrial'.

    Returns:
        A HUDLayout instance.

    Raises:
        ValueError: If the genre is not recognized.
    """
    key = genre.strip().lower().replace(" ", "_")
    if key not in _HUD_LAYOUTS:
        raise ValueError(
            f"Unknown genre '{genre}'. Available: {', '.join(sorted(_HUD_LAYOUTS))}"
        )
    return _HUD_LAYOUTS[key]


def list_genres() -> List[str]:
    """Return all supported genre keys."""
    return sorted(_HUD_LAYOUTS.keys())
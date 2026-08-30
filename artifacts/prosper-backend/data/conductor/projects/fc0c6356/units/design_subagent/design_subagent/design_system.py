"""Core design system definitions for Sky Colony Defense.

This module defines the genre-aware color palette, typography scale, and HUD
layout specifications used across all downstream systems (UI, asset generation,
gameplay feedback).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Tuple, Union

# ---------------------------------------------------------------------------
# Color Palette
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class ColorPalette:
    """A genre-aware color palette for the sky colony aesthetic.

    Colors are stored as hex strings (without leading '#') for easy use in
    Roblox Color3.fromHex() and web contexts.
    """

    # Primary: sky blues and teals
    primary: str = "4A90D9"          # Main UI accent, turret highlights
    primary_dark: str = "2C5F8A"     # Pressed states, shadows
    primary_light: str = "7AB8F5"    # Hover states, glows

    # Secondary: warm golds for energy and rewards
    secondary: str = "F5A623"        # Energy, currency, wave banners
    secondary_dark: str = "C77E1A"   # Depressed buttons, borders
    secondary_light: str = "FFC966"  # Highlights, particle effects

    # Accent: violet for magic/alien elements
    accent: str = "9B59B6"           # Wyverns, special abilities
    accent_dark: str = "6C3A8A"      # Deep shadows
    accent_light: str = "C39BD3"     # Glows, runes

    # Backgrounds
    background: str = "0B1E2E"       # Deep night sky
    background_alt: str = "122A3A"   # Slightly lighter panels
    background_dark: str = "06121A"  # Very dark edges

    # UI surfaces
    surface: str = "1C3A4A"          # Panels, cards
    surface_alt: str = "244A5E"      # Hovered panels
    surface_border: str = "3A6B7F"   # Borders, dividers

    # Text
    text_primary: str = "E8F0F8"     # Main text
    text_secondary: str = "A0B8C8"   # Subtext, labels
    text_disabled: str = "5A7A8A"    # Disabled elements

    # Feedback
    success: str = "2ECC71"          # Build success, health
    warning: str = "F39C12"          # Low ammo, warnings
    danger: str = "E74C3C"           # Critical health, enemy damage
    info: str = "3498DB"             # Notifications

    def to_dict(self) -> Dict[str, str]:
        """Return palette as a flat dictionary of hex strings."""
        return {
            key: value
            for key, value in self.__dict__.items()
            if isinstance(value, str) and len(value) == 6
        }

    def validate(self) -> bool:
        """Check that all hex colors are valid 6-digit hex codes."""
        import re
        hex_pattern = re.compile(r"^[0-9A-Fa-f]{6}$")
        for key, value in self.to_dict().items():
            if not hex_pattern.match(value):
                return False
        return True


# ---------------------------------------------------------------------------
# Typography
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class Typography:
    """Typography scale for UI elements.

    Font families are chosen for readability on Roblox's default UI system.
    Sizes are in scale units (Roblox TextSize).
    """

    # Font families (Roblox Enum.Font names)
    font_heading: str = "GothamBlack"
    font_body: str = "Gotham"
    font_mono: str = "RobotoMono"

    # Sizes (in points)
    size_display: int = 48
    size_h1: int = 36
    size_h2: int = 28
    size_h3: int = 22
    size_body: int = 18
    size_small: int = 14
    size_tiny: int = 12

    # Weights (Roblox TextXAlignment? Actually we use FontWeight via Font)
    weight_bold: str = "Bold"
    weight_medium: str = "Medium"
    weight_regular: str = "Regular"

    def to_dict(self) -> Dict[str, Union[str, int]]:
        """Return typography as a flat dictionary."""
        return {
            key: value
            for key, value in self.__dict__.items()
            if isinstance(value, (str, int))
        }


# ---------------------------------------------------------------------------
# HUD Layout
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class HUDLayout:
    """Screen-space layout for HUD elements.

    Positions are defined as anchor points and offsets relative to the
    Roblox screen. Each element is a dict with:
        - anchor: (x, y) in normalized coordinates (0-1)
        - offset: (x, y) in pixels from anchor
        - size: (width, height) in pixels
        - alignment: "left" | "center" | "right" (horizontal)
    """

    # Health bar (top-left)
    health_bar: Dict[str, Union[Tuple[float, float], Tuple[int, int], str]] = field(
        default_factory=lambda: {
            "anchor": (0.02, 0.02),
            "offset": (0, 0),
            "size": (200, 20),
            "alignment": "left",
        }
    )

    # Ammo counter (top-right)
    ammo_counter: Dict[str, Union[Tuple[float, float], Tuple[int, int], str]] = field(
        default_factory=lambda: {
            "anchor": (0.98, 0.02),
            "offset": (-200, 0),
            "size": (180, 30),
            "alignment": "right",
        }
    )

    # Wave counter (top-center)
    wave_counter: Dict[str, Union[Tuple[float, float], Tuple[int, int], str]] = field(
        default_factory=lambda: {
            "anchor": (0.5, 0.02),
            "offset": (0, 0),
            "size": (200, 30),
            "alignment": "center",
        }
    )

    # Turret build menu (bottom-center)
    build_menu: Dict[str, Union[Tuple[float, float], Tuple[int, int], str]] = field(
        default_factory=lambda: {
            "anchor": (0.5, 0.98),
            "offset": (0, -120),
            "size": (600, 100),
            "alignment": "center",
        }
    )

    # Selected turret info (right side)
    turret_info: Dict[str, Union[Tuple[float, float], Tuple[int, int], str]] = field(
        default_factory=lambda: {
            "anchor": (0.98, 0.5),
            "offset": (-250, 0),
            "size": (220, 200),
            "alignment": "right",
        }
    )

    # Boss warning banner (center)
    boss_banner: Dict[str, Union[Tuple[float, float], Tuple[int, int], str]] = field(
        default_factory=lambda: {
            "anchor": (0.5, 0.5),
            "offset": (0, -100),
            "size": (400, 60),
            "alignment": "center",
        }
    )

    def to_dict(self) -> Dict[str, Dict]:
        """Return layout as a dictionary of element specs."""
        return {
            "health_bar": self.health_bar,
            "ammo_counter": self.ammo_counter,
            "wave_counter": self.wave_counter,
            "build_menu": self.build_menu,
            "turret_info": self.turret_info,
            "boss_banner": self.boss_banner,
        }

    def validate(self) -> bool:
        """Check that all required elements are present and well-formed."""
        required = [
            "health_bar",
            "ammo_counter",
            "wave_counter",
            "build_menu",
            "turret_info",
            "boss_banner",
        ]
        for key in required:
            if key not in self.to_dict():
                return False
            element = getattr(self, key)
            if not all(k in element for k in ("anchor", "offset", "size", "alignment")):
                return False
        return True


# ---------------------------------------------------------------------------
# Full Design Spec
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class DesignSpec:
    """Aggregated design system specification."""

    palette: ColorPalette = field(default_factory=ColorPalette)
    typography: Typography = field(default_factory=Typography)
    hud: HUDLayout = field(default_factory=HUDLayout)

    def to_dict(self) -> Dict[str, Dict]:
        """Return the complete design spec as nested dictionaries."""
        return {
            "palette": self.palette.to_dict(),
            "typography": self.typography.to_dict(),
            "hud": self.hud.to_dict(),
        }

    def validate(self) -> bool:
        """Validate all components."""
        return (
            self.palette.validate()
            and self.typography.validate()
            and self.hud.validate()
        )


def get_design_spec() -> DesignSpec:
    """Return the canonical design specification for the game."""
    return DesignSpec()
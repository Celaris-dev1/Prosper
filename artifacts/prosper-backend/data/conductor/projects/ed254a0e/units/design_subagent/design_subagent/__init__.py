"""
Design Subagent package.

Exposes the design specification generator for Flappy Orbit v3.
"""

from .design_spec import (
    DesignSpec,
    ColorPalette,
    Typography,
    HUDLayout,
    AssetPrompts,
    generate_design_spec,
    validate_design_spec
)

__all__ = [
    "DesignSpec",
    "ColorPalette",
    "Typography",
    "HUDLayout",
    "AssetPrompts",
    "generate_design_spec",
    "validate_design_spec"
]
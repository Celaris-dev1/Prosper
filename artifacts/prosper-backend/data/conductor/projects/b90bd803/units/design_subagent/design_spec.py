"""
Design Subagent for Snake Micro.

Provides genre-aware design configuration (color palette, HUD layout, typography,
asset prompts) consumed by all downstream systems. This module is self-contained
and has no external dependencies.
"""

from typing import Dict, Any, List, Optional
import re


class DesignSpec:
    """
    Central design specification for the Snake Micro game.

    Attributes:
        colors (Dict[str, str]): Hex color codes for various game elements.
        hud (Dict[str, Any]): HUD layout configuration (positions, sizes).
        typography (Dict[str, Any]): Font family and size settings.
        asset_prompts (Dict[str, str]): Prompts for generating game assets.
    """

    # Default color palette for a retro arcade snake game
    DEFAULT_COLORS: Dict[str, str] = {
        "background": "#1a1a2e",      # deep navy
        "grid_line": "#16213e",       # slightly lighter than bg
        "snake_head": "#0f3460",      # dark blue
        "snake_body": "#e94560",      # coral red
        "food": "#f5c518",            # gold yellow
        "text_primary": "#ffffff",    # white
        "text_secondary": "#a0a0a0",  # light gray
        "game_over_overlay": "#000000", # black overlay
        "score_panel_bg": "#16213e",  # same as grid line
        "border": "#e94560"           # coral red for borders
    }

    # Default HUD layout (relative to canvas size; 0..1 fractions)
    DEFAULT_HUD: Dict[str, Any] = {
        "score": {
            "position": {"x": 0.02, "y": 0.02},  # top-left
            "font_size": 24,
            "align": "left"
        },
        "high_score": {
            "position": {"x": 0.98, "y": 0.02},  # top-right
            "font_size": 20,
            "align": "right"
        },
        "game_over": {
            "position": {"x": 0.5, "y": 0.5},    # center
            "font_size": 48,
            "align": "center"
        },
        "restart_hint": {
            "position": {"x": 0.5, "y": 0.6},    # below center
            "font_size": 18,
            "align": "center"
        }
    }

    # Default typography settings
    DEFAULT_TYPOGRAPHY: Dict[str, Any] = {
        "font_family": "Press Start 2P, monospace",  # pixel-style font
        "sizes": {
            "score": 24,
            "high_score": 20,
            "game_over": 48,
            "restart_hint": 18
        },
        "line_height": 1.2
    }

    # Default asset prompts for AI image generation (if needed)
    DEFAULT_ASSET_PROMPTS: Dict[str, str] = {
        "background": "Retro arcade game background, dark navy grid, subtle glow, 16-bit style",
        "snake_head": "Pixel art snake head, dark blue with red eye, facing right, 16x16",
        "snake_body": "Pixel art snake body segment, coral red with darker red pattern, 16x16",
        "food": "Pixel art apple or glowing orb, gold/yellow, 16x16, with sparkle effect",
        "game_over_overlay": "Semi-transparent black overlay with pixelated border",
        "score_panel": "Retro score panel, dark blue with coral red border, pixel style"
    }

    def __init__(
        self,
        colors: Optional[Dict[str, str]] = None,
        hud: Optional[Dict[str, Any]] = None,
        typography: Optional[Dict[str, Any]] = None,
        asset_prompts: Optional[Dict[str, str]] = None
    ) -> None:
        """
        Initialize a DesignSpec instance with optional overrides.

        Args:
            colors: Custom color palette (partial or full). Must contain valid hex colors.
            hud: Custom HUD layout (partial or full). Must match expected structure.
            typography: Custom typography settings (partial or full).
            asset_prompts: Custom asset prompts.

        Raises:
            ValueError: If any provided value fails validation.
        """
        # Validate and merge colors
        self.colors = self._validate_colors(colors) if colors else dict(self.DEFAULT_COLORS)
        # Validate and merge HUD
        self.hud = self._validate_hud(hud) if hud else self._deep_copy(self.DEFAULT_HUD)
        # Validate and merge typography
        self.typography = self._validate_typography(typography) if typography else self._deep_copy(self.DEFAULT_TYPOGRAPHY)
        # Validate and merge asset prompts
        self.asset_prompts = self._validate_asset_prompts(asset_prompts) if asset_prompts else dict(self.DEFAULT_ASSET_PROMPTS)

    def get_full_spec(self) -> Dict[str, Any]:
        """
        Return the complete design specification as a dictionary.

        Returns:
            Dict containing colors, hud, typography, and asset_prompts.
        """
        return {
            "colors": self.colors,
            "hud": self.hud,
            "typography": self.typography,
            "asset_prompts": self.asset_prompts
        }

    def get_color(self, key: str) -> str:
        """
        Get a specific color by key.

        Args:
            key: The color key (e.g., 'background', 'snake_head').

        Returns:
            Hex color string.

        Raises:
            KeyError: If the key does not exist.
        """
        if key not in self.colors:
            raise KeyError(f"Color key '{key}' not found in palette.")
        return self.colors[key]

    def get_hud_element(self, element: str) -> Dict[str, Any]:
        """
        Get HUD configuration for a specific element.

        Args:
            element: Name of the HUD element (e.g., 'score', 'game_over').

        Returns:
            Dict with position, font_size, align.

        Raises:
            KeyError: If the element does not exist.
        """
        if element not in self.hud:
            raise KeyError(f"HUD element '{element}' not found.")
        return self._deep_copy(self.hud[element])

    def generate_asset_prompt(self, asset_key: str) -> str:
        """
        Generate a prompt for a given asset key.

        Args:
            asset_key: Key identifying the asset (e.g., 'snake_head').

        Returns:
            The prompt string.

        Raises:
            KeyError: If the asset key does not exist.
        """
        if asset_key not in self.asset_prompts:
            raise KeyError(f"Asset prompt key '{asset_key}' not found.")
        return self.asset_prompts[asset_key]

    # ------------------------------------------------------------------
    # Internal validation and merging helpers
    # ------------------------------------------------------------------

    @classmethod
    def _validate_colors(cls, colors: Dict[str, str]) -> Dict[str, str]:
        """Validate and merge a partial color palette."""
        if not isinstance(colors, dict):
            raise ValueError("Colors must be a dictionary.")
        merged = dict(cls.DEFAULT_COLORS)
        for key, value in colors.items():
            if not isinstance(value, str) or not re.fullmatch(r"#[0-9a-fA-F]{6}", value):
                raise ValueError(f"Invalid hex color for '{key}': {value!r}")
            merged[key] = value
        # Ensure all default keys are present
        for key in cls.DEFAULT_COLORS:
            if key not in merged:
                raise ValueError(f"Missing required color key: {key}")
        return merged

    @classmethod
    def _validate_hud(cls, hud: Dict[str, Any]) -> Dict[str, Any]:
        """Validate and merge a partial HUD layout."""
        if not isinstance(hud, dict):
            raise ValueError("HUD must be a dictionary.")
        merged = cls._deep_copy(cls.DEFAULT_HUD)
        for element, config in hud.items():
            if element not in merged:
                raise ValueError(f"Unknown HUD element: {element}")
            if not isinstance(config, dict):
                raise ValueError(f"HUD config for '{element}' must be a dictionary.")
            # Validate position
            pos = config.get("position", merged[element]["position"])
            if not isinstance(pos, dict) or not all(k in pos for k in ("x", "y")):
                raise ValueError(f"HUD position for '{element}' must have x and y.")
            if not (0.0 <= pos["x"] <= 1.0 and 0.0 <= pos["y"] <= 1.0):
                raise ValueError(f"HUD position for '{element}' must be between 0 and 1.")
            # Validate font_size
            font_size = config.get("font_size", merged[element]["font_size"])
            if not isinstance(font_size, (int, float)) or font_size <= 0:
                raise ValueError(f"Invalid font_size for '{element}'.")
            # Validate align
            align = config.get("align", merged[element]["align"])
            if align not in ("left", "center", "right"):
                raise ValueError(f"Invalid align for '{element}': {align}")
            # Merge
            merged[element].update(config)
        return merged

    @classmethod
    def _validate_typography(cls, typography: Dict[str, Any]) -> Dict[str, Any]:
        """Validate and merge partial typography settings."""
        if not isinstance(typography, dict):
            raise ValueError("Typography must be a dictionary.")
        merged = cls._deep_copy(cls.DEFAULT_TYPOGRAPHY)
        if "font_family" in typography:
            if not isinstance(typography["font_family"], str) or not typography["font_family"].strip():
                raise ValueError("font_family must be a non-empty string.")
            merged["font_family"] = typography["font_family"]
        if "sizes" in typography:
            if not isinstance(typography["sizes"], dict):
                raise ValueError("sizes must be a dictionary.")
            for key, size in typography["sizes"].items():
                if key not in merged["sizes"]:
                    raise ValueError(f"Unknown typography size key: {key}")
                if not isinstance(size, (int, float)) or size <= 0:
                    raise ValueError(f"Invalid size for typography key '{key}'.")
                merged["sizes"][key] = size
        if "line_height" in typography:
            lh = typography["line_height"]
            if not isinstance(lh, (int, float)) or lh <= 0:
                raise ValueError("line_height must be a positive number.")
            merged["line_height"] = lh
        return merged

    @classmethod
    def _validate_asset_prompts(cls, prompts: Dict[str, str]) -> Dict[str, str]:
        """Validate and merge partial asset prompts."""
        if not isinstance(prompts, dict):
            raise ValueError("Asset prompts must be a dictionary.")
        merged = dict(cls.DEFAULT_ASSET_PROMPTS)
        for key, value in prompts.items():
            if key not in merged:
                raise ValueError(f"Unknown asset prompt key: {key}")
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"Asset prompt for '{key}' must be a non-empty string.")
            merged[key] = value
        return merged

    @staticmethod
    def _deep_copy(data: Dict[str, Any]) -> Dict[str, Any]:
        """Deep copy a dictionary (simple recursive copy)."""
        import copy
        return copy.deepcopy(data)


# ----------------------------------------------------------------------
# Usage example (commented out for production)
# ----------------------------------------------------------------------
# if __name__ == "__main__":
#     # Create a default design spec
#     spec = DesignSpec()
#     print(spec.get_full_spec())
#
#     # Override some colors
#     custom = DesignSpec(
#         colors={"snake_head": "#00ff00", "food": "#ff00ff"},
#         hud={"score": {"font_size": 32}}
#     )
#     print(custom.get_color("snake_head"))  # #00ff00
#     print(custom.get_hud_element("score"))
#     print(custom.generate_asset_prompt("snake_head"))
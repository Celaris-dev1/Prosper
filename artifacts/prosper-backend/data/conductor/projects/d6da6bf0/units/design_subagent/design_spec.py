"""
Design Specification Subagent for Snake Micro v2.

Provides genre-aware color palette, HUD layout, typography, and asset prompts
for the snake game. This module is consumed by all downstream systems to ensure
visual consistency.

Usage:
    from design_spec import get_design_spec, generate_asset_prompt
    spec = get_design_spec()
    prompt = generate_asset_prompt("snake_head")
"""

from typing import Dict, Any, List, Optional
from dataclasses import dataclass, field


# ---------------------------------------------------------------------------
# Color Palette (Genre: classic arcade snake)
# ---------------------------------------------------------------------------
@dataclass(frozen=True)
class ColorPalette:
    """Color palette for the snake game."""
    background: str = "#1a1a2e"       # Deep navy for main playfield
    grid_line: str = "#16213e"        # Subtle grid lines
    snake_head: str = "#00ff87"       # Bright neon green
    snake_body: str = "#00b894"       # Slightly darker green
    food: str = "#ff6b6b"             # Red/orange for food
    score_text: str = "#ffffff"       # White for score
    game_over_bg: str = "rgba(0,0,0,0.7)"  # Semi-transparent overlay
    game_over_text: str = "#ff4757"   # Red for game over title
    button_text: str = "#ffffff"      # White for buttons
    button_bg: str = "#2ed573"        # Green for buttons
    button_hover: str = "#7bed9f"     # Lighter green on hover

    def to_dict(self) -> Dict[str, str]:
        """Return palette as a dictionary for easy serialization."""
        return {
            "background": self.background,
            "grid_line": self.grid_line,
            "snake_head": self.snake_head,
            "snake_body": self.snake_body,
            "food": self.food,
            "score_text": self.score_text,
            "game_over_bg": self.game_over_bg,
            "game_over_text": self.game_over_text,
            "button_text": self.button_text,
            "button_bg": self.button_bg,
            "button_hover": self.button_hover,
        }


# ---------------------------------------------------------------------------
# HUD Layout
# ---------------------------------------------------------------------------
@dataclass(frozen=True)
class HudLayout:
    """Layout specifications for the game HUD."""
    score_position: str = "top-left"          # Score displayed top-left
    score_margin: int = 10                    # Margin from screen edge (px)
    score_font_size: int = 24                 # Font size for score (px)
    game_over_center: bool = True             # Game over overlay centered
    game_over_width: int = 300                # Overlay width (px)
    game_over_height: int = 200               # Overlay height (px)
    game_over_border_radius: int = 10         # Rounded corners (px)
    button_width: int = 150                   # Button width (px)
    button_height: int = 50                   # Button height (px)
    button_spacing: int = 20                  # Space between buttons (px)

    def to_dict(self) -> Dict[str, Any]:
        """Return layout as a dictionary."""
        return {
            "score_position": self.score_position,
            "score_margin": self.score_margin,
            "score_font_size": self.score_font_size,
            "game_over_center": self.game_over_center,
            "game_over_width": self.game_over_width,
            "game_over_height": self.game_over_height,
            "game_over_border_radius": self.game_over_border_radius,
            "button_width": self.button_width,
            "button_height": self.button_height,
            "button_spacing": self.button_spacing,
        }


# ---------------------------------------------------------------------------
# Typography
# ---------------------------------------------------------------------------
@dataclass(frozen=True)
class Typography:
    """Typography settings for the game."""
    font_family: str = "'Press Start 2P', 'Courier New', monospace"  # Retro pixel font
    score_size: int = 24                 # Score text size (px)
    game_over_title_size: int = 36       # Game over title size (px)
    game_over_message_size: int = 18     # Game over message size (px)
    button_text_size: int = 16           # Button label size (px)
    line_height: float = 1.5             # Default line height

    def to_dict(self) -> Dict[str, Any]:
        """Return typography as a dictionary."""
        return {
            "font_family": self.font_family,
            "score_size": self.score_size,
            "game_over_title_size": self.game_over_title_size,
            "game_over_message_size": self.game_over_message_size,
            "button_text_size": self.button_text_size,
            "line_height": self.line_height,
        }


# ---------------------------------------------------------------------------
# Asset Prompts (for future sprite/texture generation)
# ---------------------------------------------------------------------------
ASSET_PROMPTS: Dict[str, str] = {
    "snake_head": "16x16 pixel art snake head facing right, neon green with darker outline, transparent background",
    "snake_body": "16x16 pixel art snake body segment, solid neon green, transparent background",
    "food": "16x16 pixel art apple, bright red with shine, transparent background",
    "game_over_bg": "dark semi-transparent overlay with subtle vignette, no text, suitable for game over screen",
    "button": "16x16 pixel art button, green with darker border, transparent background",
    "background": "tileable dark navy background with faint grid lines, 16x16 pixel art",
}


def generate_asset_prompt(asset_key: str) -> str:
    """
    Return the asset generation prompt for a given key.

    Args:
        asset_key: Key for the asset (e.g., 'snake_head').

    Returns:
        The prompt string for the asset.

    Raises:
        KeyError: If the asset key is not recognized.
    """
    if asset_key not in ASSET_PROMPTS:
        raise KeyError(f"Unknown asset key: {asset_key}. Available: {list(ASSET_PROMPTS.keys())}")
    return ASSET_PROMPTS[asset_key]


# ---------------------------------------------------------------------------
# Main Spec Aggregator
# ---------------------------------------------------------------------------
def get_design_spec() -> Dict[str, Any]:
    """
    Return the complete design specification as a dictionary.

    This is the primary interface for downstream consumers.
    """
    return {
        "palette": ColorPalette().to_dict(),
        "hud_layout": HudLayout().to_dict(),
        "typography": Typography().to_dict(),
        "asset_prompts": ASSET_PROMPTS,
    }


# ---------------------------------------------------------------------------
# Validation (for internal sanity checks)
# ---------------------------------------------------------------------------
def _validate_spec() -> bool:
    """Basic validation that the spec is well-formed."""
    spec = get_design_spec()
    required_sections = ["palette", "hud_layout", "typography", "asset_prompts"]
    if not all(section in spec for section in required_sections):
        return False
    # Check that all asset prompts are strings
    if not all(isinstance(v, str) for v in spec["asset_prompts"].values()):
        return False
    return True


# ---------------------------------------------------------------------------
# Usage Example (commented out for production)
# ---------------------------------------------------------------------------
# if __name__ == "__main__":
#     spec = get_design_spec()
#     print(spec)
#     print(generate_asset_prompt("snake_head"))
#     assert _validate_spec()
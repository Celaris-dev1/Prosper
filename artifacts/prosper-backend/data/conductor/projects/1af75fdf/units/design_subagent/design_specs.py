"""
Design Subagent for Roguelike Dungeon v2.

Provides genre-aware color palettes, typography, HUD layout, and asset prompt templates.
All methods return plain Python dicts to be consumed by downstream systems.
"""

from typing import Dict, List, Any
import copy

# ---------------------------------------------------------------------------
# Palette
# ---------------------------------------------------------------------------

def get_palette() -> Dict[str, str]:
    """
    Returns the core color palette for the roguelike dungeon theme.
    Colors are hex strings suitable for web and game engines.
    """
    return {
        "background_deep": "#1a1a2e",
        "background_mid": "#16213e",
        "background_light": "#0f3460",
        "primary": "#e94560",
        "secondary": "#533483",
        "accent": "#f5f5f5",
        "gold": "#f9d71c",
        "health": "#ff4d4d",
        "mana": "#4d79ff",
        "text_primary": "#e0e0e0",
        "text_secondary": "#a0a0a0",
        "text_highlight": "#f9d71c",
        "danger": "#ff3333",
        "success": "#4caf50",
        "ui_panel": "#2c2c3e",
        "ui_border": "#4a4a5a",
        "floor": "#3a3a4a",
        "wall": "#2a2a3a",
        "door": "#6b4f3a",
        "chest": "#8b5a2b",
        "torch_glow": "#ffa500",
    }

# ---------------------------------------------------------------------------
# Typography
# ---------------------------------------------------------------------------

def get_typography() -> Dict[str, Dict[str, Any]]:
    """
    Returns typography specifications for HUD, menus, and in‑game text.
    Font families are examples; adjust to available assets.
    """
    return {
        "hud": {
            "font_family": "monospace",
            "font_size": 14,
            "font_weight": "bold",
            "color": get_palette()["text_primary"],
            "letter_spacing": 1,
        },
        "heading": {
            "font_family": "serif",
            "font_size": 28,
            "font_weight": "bold",
            "color": get_palette()["text_highlight"],
            "shadow": "2px 2px 4px rgba(0,0,0,0.8)",
        },
        "body": {
            "font_family": "sans-serif",
            "font_size": 12,
            "font_weight": "normal",
            "color": get_palette()["text_secondary"],
        },
        "numbers": {
            "font_family": "monospace",
            "font_size": 16,
            "font_weight": "bold",
            "color": get_palette()["gold"],
        },
    }

# ---------------------------------------------------------------------------
# HUD Layout
# ---------------------------------------------------------------------------

def get_hud_layout() -> Dict[str, Dict[str, Any]]:
    """
    Returns HUD layout specifications as relative positions (0.0 to 1.0 of screen).
    Positions are anchored to screen edges.
    """
    return {
        "health_bar": {
            "anchor": "top_left",
            "x": 0.02,
            "y": 0.02,
            "width": 0.25,
            "height": 0.03,
            "color": get_palette()["health"],
        },
        "mana_bar": {
            "anchor": "top_left",
            "x": 0.02,
            "y": 0.06,
            "width": 0.25,
            "height": 0.03,
            "color": get_palette()["mana"],
        },
        "gold_counter": {
            "anchor": "top_right",
            "x": -0.02,
            "y": 0.02,
            "width": 0.15,
            "height": 0.04,
            "icon": "gold_coin",
        },
        "inventory_slots": {
            "anchor": "bottom_left",
            "x": 0.02,
            "y": -0.02,
            "slot_size": 0.06,
            "spacing": 0.01,
            "max_slots": 10,
            "background": get_palette()["ui_panel"],
        },
        "minimap": {
            "anchor": "bottom_right",
            "x": -0.02,
            "y": -0.02,
            "width": 0.2,
            "height": 0.2,
            "background": get_palette()["background_mid"],
        },
        "message_log": {
            "anchor": "bottom_center",
            "x": 0,
            "y": -0.02,
            "width": 0.5,
            "height": 0.1,
            "lines": 4,
            "font": get_typography()["hud"],
        },
        "level_indicator": {
            "anchor": "top_center",
            "x": 0,
            "y": 0.02,
            "width": 0.1,
            "height": 0.04,
            "font": get_typography()["heading"],
        },
    }

# ---------------------------------------------------------------------------
# Asset Prompt Templates
# ---------------------------------------------------------------------------

def get_asset_prompt_templates() -> Dict[str, str]:
    """
    Returns templates for generating pixel art assets via AI or manual design.
    Each template includes placeholders like {subject}, {style}, {palette}.
    """
    palette = get_palette()
    # Use a few key colors in the prompt
    palette_desc = (
        f"dark fantasy palette with deep blues (#{palette['background_deep'][1:]}), "
        f"crimson (#{palette['primary'][1:]}), gold (#{palette['gold'][1:]})"
    )
    return {
        "character": (
            "16x16 pixel art of a {character_class} adventurer, "
            "facing right, full body, idle stance, "
            "wearing {armor_description}, holding {weapon_description}, "
            "style: {style}, colors: {palette_desc}"
        ),
        "enemy": (
            "16x16 pixel art of a {enemy_type}, menacing pose, "
            "dark fantasy style, glowing eyes, "
            "palette: {palette_desc}, background transparent"
        ),
        "item": (
            "16x16 pixel art of a {item_name}, {item_rarity} quality, "
            "glowing outline, top‑down or isometric view, "
            "palette: {palette_desc}, background transparent"
        ),
        "tile": (
            "16x16 seamless tile of {tile_type}, top‑down view, "
            "dark dungeon floor, subtle texture, "
            "palette: {palette_desc}"
        ),
        "ui_icon": (
            "32x32 pixel art icon for {ui_element}, flat design, "
            "high contrast, palette: {palette_desc}, background transparent"
        ),
    }

# ---------------------------------------------------------------------------
# Combined Design Spec
# ---------------------------------------------------------------------------

def get_full_design_spec() -> Dict[str, Any]:
    """
    Returns the complete design specification as a single dictionary.
    Useful for serialization or passing to other systems.
    """
    return {
        "palette": get_palette(),
        "typography": get_typography(),
        "hud_layout": get_hud_layout(),
        "asset_prompt_templates": get_asset_prompt_templates(),
        "meta": {
            "project": "Roguelike Dungeon v2",
            "genre": "dungeon roguelike",
            "version": "1.0.0",
        },
    }

# ---------------------------------------------------------------------------
# Usage Example (for developers)
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    # Print the full spec as JSON for quick inspection
    import json
    spec = get_full_design_spec()
    print(json.dumps(spec, indent=2))
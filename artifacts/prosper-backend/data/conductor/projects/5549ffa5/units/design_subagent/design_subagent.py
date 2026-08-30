"""
Design Subagent Service

Provides genre-aware design guidance: color palette, HUD layout, typography,
and asset prompts. Consumed by downstream systems.

This is a pure library with no I/O; all functions are deterministic and safe.
"""

from typing import Dict, List, Any

# -----------------------------------------------------------------------------
# Genre definitions
# -----------------------------------------------------------------------------

# Each genre defines:
#   palette:        list of hex colors for UI and assets
#   hud_layout:     dict describing HUD element positions and style
#   typography:     dict with font families, sizes, and weights
#   asset_prompts:  dict mapping asset type to a prompt template

GENRE_SPECS: Dict[str, Dict[str, Any]] = {
    "sci-fi": {
        "palette": ["#00E5FF", "#FF3D00", "#1A1A2E", "#16213E", "#0F3460"],
        "hud_layout": {
            "health": {"position": "bottom-left", "style": "sleek", "color": "#FF3D00"},
            "ammo": {"position": "bottom-right", "style": "sleek", "color": "#00E5FF"},
            "minimap": {"position": "top-right", "style": "translucent", "color": "#1A1A2E"},
            "objective": {"position": "top-center", "style": "glowing", "color": "#00E5FF"},
        },
        "typography": {
            "font_family": "Orbitron, sans-serif",
            "base_size": 14,
            "heading_size": 24,
            "weight": "bold",
        },
        "asset_prompts": {
            "character": "sci-fi soldier, futuristic armor, neon accents, high detail, concept art",
            "weapon": "futuristic laser rifle, glowing energy core, sleek design, sci-fi",
            "environment": "futuristic arena, neon lights, metallic surfaces, holographic elements",
            "enemy": "alien creature, biomechanical, glowing eyes, sci-fi horror",
        },
    },
    "fantasy": {
        "palette": ["#FFD700", "#8B4513", "#2E8B57", "#4B0082", "#FF8C00"],
        "hud_layout": {
            "health": {"position": "bottom-left", "style": "ornate", "color": "#FFD700"},
            "ammo": {"position": "bottom-right", "style": "ornate", "color": "#8B4513"},
            "minimap": {"position": "top-right", "style": "parchment", "color": "#2E8B57"},
            "objective": {"position": "top-center", "style": "glowing", "color": "#FFD700"},
        },
        "typography": {
            "font_family": "MedievalSharp, serif",
            "base_size": 14,
            "heading_size": 24,
            "weight": "normal",
        },
        "asset_prompts": {
            "character": "fantasy warrior, medieval armor, glowing runes, high detail, concept art",
            "weapon": "enchanted sword, magical aura, ornate hilt, fantasy",
            "environment": "ancient castle, mystical forest, torch-lit corridors, fantasy",
            "enemy": "mythical beast, dragon-like, scales, glowing eyes, fantasy",
        },
    },
    "post-apocalyptic": {
        "palette": ["#A0522D", "#556B2F", "#808080", "#CD853F", "#000000"],
        "hud_layout": {
            "health": {"position": "bottom-left", "style": "scavenged", "color": "#CD853F"},
            "ammo": {"position": "bottom-right", "style": "scavenged", "color": "#A0522D"},
            "minimap": {"position": "top-right", "style": "rusty", "color": "#556B2F"},
            "objective": {"position": "top-center", "style": "warning", "color": "#CD853F"},
        },
        "typography": {
            "font_family": "Courier New, monospace",
            "base_size": 14,
            "heading_size": 22,
            "weight": "bold",
        },
        "asset_prompts": {
            "character": "raider survivor, makeshift armor, dirt and grime, post-apocalyptic",
            "weapon": "rusty pipe rifle, scavenged parts, duct tape, post-apocalyptic",
            "environment": "abandoned city, ruins, overgrown, dusty, post-apocalyptic",
            "enemy": "mutant creature, irradiated, twisted, post-apocalyptic",
        },
    },
    "cyberpunk": {
        "palette": ["#FF00FF", "#00FFFF", "#000000", "#1A1A2E", "#FFD700"],
        "hud_layout": {
            "health": {"position": "bottom-left", "style": "glitch", "color": "#FF00FF"},
            "ammo": {"position": "bottom-right", "style": "glitch", "color": "#00FFFF"},
            "minimap": {"position": "top-right", "style": "holographic", "color": "#1A1A2E"},
            "objective": {"position": "top-center", "style": "neon", "color": "#FF00FF"},
        },
        "typography": {
            "font_family": "Share Tech Mono, monospace",
            "base_size": 14,
            "heading_size": 24,
            "weight": "normal",
        },
        "asset_prompts": {
            "character": "cyberpunk mercenary, cybernetic implants, neon signs reflection, cyberpunk",
            "weapon": "energy pistol, glowing circuits, chrome finish, cyberpunk",
            "environment": "neon-lit city street, rain, holographic ads, cyberpunk",
            "enemy": "cyborg thug, mechanical parts, glowing red eyes, cyberpunk",
        },
    },
    "military": {
        "palette": ["#4A4A4A", "#2F4F4F", "#6B8E23", "#8B0000", "#1C1C1C"],
        "hud_layout": {
            "health": {"position": "bottom-left", "style": "tactical", "color": "#6B8E23"},
            "ammo": {"position": "bottom-right", "style": "tactical", "color": "#8B0000"},
            "minimap": {"position": "top-right", "style": "digital", "color": "#4A4A4A"},
            "objective": {"position": "top-center", "style": "tactical", "color": "#6B8E23"},
        },
        "typography": {
            "font_family": "Arial, sans-serif",
            "base_size": 14,
            "heading_size": 22,
            "weight": "bold",
        },
        "asset_prompts": {
            "character": "special forces soldier, tactical gear, camouflage, military",
            "weapon": "assault rifle, rail attachments, desert tan, military",
            "environment": "war-torn city, sandbags, military vehicles, military",
            "enemy": "insurgent fighter, masked, AK-47, military",
        },
    },
    "horror": {
        "palette": ["#1A1A1A", "#800000", "#4B0082", "#556B2F", "#C0C0C0"],
        "hud_layout": {
            "health": {"position": "bottom-left", "style": "dripping", "color": "#800000"},
            "ammo": {"position": "bottom-right", "style": "frayed", "color": "#C0C0C0"},
            "minimap": {"position": "top-right", "style": "flickering", "color": "#1A1A1A"},
            "objective": {"position": "top-center", "style": "bloody", "color": "#800000"},
        },
        "typography": {
            "font_family": "Creepster, cursive",
            "base_size": 14,
            "heading_size": 24,
            "weight": "normal",
        },
        "asset_prompts": {
            "character": "survivor, blood-stained clothes, terrified expression, horror",
            "weapon": "rusty machete, dried blood, worn handle, horror",
            "environment": "abandoned asylum, flickering lights, bloodstained walls, horror",
            "enemy": "monstrous creature, tentacles, glowing eyes, horror",
        },
    },
}

DEFAULT_GENRE = "sci-fi"

# -----------------------------------------------------------------------------
# Public API
# -----------------------------------------------------------------------------

def get_design_spec(genre: str) -> Dict[str, Any]:
    """
    Retrieve the design specification for a given genre.

    Args:
        genre: The name of the genre (case-insensitive). Must be a non-empty string.

    Returns:
        A dict containing 'palette', 'hud_layout', 'typography', and 'asset_prompts'.

    Raises:
        ValueError: If genre is not a string, empty, or not a supported genre.
    """
    if not isinstance(genre, str):
        raise ValueError("Genre must be a string")
    genre_key = genre.strip().lower()
    if not genre_key:
        raise ValueError("Genre cannot be empty")
    if genre_key not in GENRE_SPECS:
        supported = ", ".join(sorted(GENRE_SPECS.keys()))
        raise ValueError(f"Unsupported genre '{genre}'. Supported genres: {supported}")

    # Return a deep copy to prevent caller mutation
    return __deep_copy(GENRE_SPECS[genre_key])

def generate_asset_prompt(genre: str, asset_type: str) -> str:
    """
    Generate a text prompt for creating an asset of a given type within a genre.

    Args:
        genre: The genre name.
        asset_type: Type of asset (e.g., 'character', 'weapon', 'environment', 'enemy').

    Returns:
        A prompt string suitable for an AI art generator.

    Raises:
        ValueError: If genre or asset_type is invalid.
    """
    spec = get_design_spec(genre)
    if asset_type not in spec["asset_prompts"]:
        valid = ", ".join(sorted(spec["asset_prompts"].keys()))
        raise ValueError(f"Unsupported asset type '{asset_type}'. Valid types: {valid}")
    return spec["asset_prompts"][asset_type]

# -----------------------------------------------------------------------------
# Internal helpers
# -----------------------------------------------------------------------------

def __deep_copy(data: Any) -> Any:
    """Recursively copy lists and dicts to prevent mutation of internal state."""
    if isinstance(data, dict):
        return {k: __deep_copy(v) for k, v in data.items()}
    elif isinstance(data, list):
        return [__deep_copy(item) for item in data]
    else:
        return data

# -----------------------------------------------------------------------------
# Usage example (commented out)
# -----------------------------------------------------------------------------
# if __name__ == "__main__":
#     # Example: get sci-fi design spec
#     spec = get_design_spec("sci-fi")
#     print(spec["palette"])
#
#     # Example: generate a prompt for a character in a fantasy setting
#     prompt = generate_asset_prompt("fantasy", "character")
#     print(prompt)
"""
Asset generation prompts for Sky Colony Defense.

These prompts are intended for use with AI-based asset generation tools
to create consistent 3D models and textures for the game.
"""

from typing import Dict, List, Union

# Nested dictionary of prompts for each asset category.
ASSET_PROMPTS: Dict[str, Dict[str, str]] = {
    "turrets": {
        "basic": (
            "Low-poly sci-fi turret with a single barrel, metallic blue and gray, "
            "glowing cyan energy core, mounted on a circular base."
        ),
        "rapid": (
            "Low-poly twin-barrel turret, faster firing, red accents, compact design."
        ),
        "sniper": (
            "Long-range turret with a long barrel, scope, purple energy lens, sleek design."
        ),
        "cannon": (
            "Heavy artillery turret with a wide barrel, orange and black, explosive rounds."
        ),
    },
    "enemies": {
        "raider": (
            "Small agile flying ship with red sails, pirate-like, wooden hull with metal reinforcements."
        ),
        "wyvern": (
            "Green dragon-like creature with leathery wings, sharp claws, glowing eyes."
        ),
        "boss": (
            "Massive airship with purple energy shields, multiple cannons, menacing appearance."
        ),
    },
    "environment": {
        "island": (
            "Floating island with grass top, rocky bottom, small trees, waterfalls."
        ),
        "sky": (
            "Bright blue sky with fluffy clouds, sun rays."
        ),
        "clouds": (
            "Soft white clouds with slight transparency."
        ),
    },
}


def get_asset_prompts(category: str) -> Dict[str, str]:
    """
    Return the prompts for a given category.

    Args:
        category: One of "turrets", "enemies", "environment".

    Returns:
        Dictionary of prompt name to prompt text.

    Raises:
        KeyError: If the category does not exist.
    """
    if category not in ASSET_PROMPTS:
        raise KeyError(f"Unknown asset category: {category}")
    return ASSET_PROMPTS[category]


def get_all_asset_prompts() -> Dict[str, Dict[str, str]]:
    """Return the full asset prompts dictionary."""
    return ASSET_PROMPTS
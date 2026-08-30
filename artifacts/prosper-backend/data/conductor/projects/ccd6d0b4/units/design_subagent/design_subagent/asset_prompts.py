"""Asset prompt generation for Nebula Drift."""

from typing import Dict, List, Optional

# Base style description for all assets
_BASE_STYLE = "2D arcade space shooter, vibrant neon colors, dark space background, high contrast, clean vector art"

# Asset-specific prompts
_ASSET_PROMPTS = {
    "player_ship": {
        "description": "A nimble fighter ship, sleek and agile, with glowing engine trails",
        "style": _BASE_STYLE,
        "tags": ["spaceship", "player", "neon", "blue"],
    },
    "enemy_fighter": {
        "description": "Hostile enemy fighter, angular and aggressive, red accents",
        "style": _BASE_STYLE,
        "tags": ["spaceship", "enemy", "red", "aggressive"],
    },
    "asteroid": {
        "description": "Rough, irregular asteroid with craters, drifting in space",
        "style": _BASE_STYLE,
        "tags": ["asteroid", "rock", "brown", "grey"],
    },
    "boss": {
        "description": "Colossal boss ship, heavily armored, menacing, with multiple turrets",
        "style": _BASE_STYLE,
        "tags": ["boss", "spaceship", "large", "purple"],
    },
    "laser_bolt": {
        "description": "Rapid laser bolt, bright cyan, glowing trail",
        "style": _BASE_STYLE,
        "tags": ["laser", "projectile", "cyan"],
    },
    "explosion": {
        "description": "Explosion effect, orange and yellow flames, particles",
        "style": _BASE_STYLE,
        "tags": ["explosion", "fire", "orange"],
    },
    "powerup": {
        "description": "Power-up icon, glowing green, with a lightning bolt symbol",
        "style": _BASE_STYLE,
        "tags": ["powerup", "green", "icon"],
    },
    "background_stars": {
        "description": "Parallax starfield background, distant stars and nebula clouds",
        "style": _BASE_STYLE,
        "tags": ["background", "stars", "nebula"],
    },
}

def list_asset_types() -> List[str]:
    """Return available asset type names."""
    return list(_ASSET_PROMPTS.keys())

def get_asset_prompts(asset_type: Optional[str] = None) -> Dict[str, Dict[str, str]]:
    """Return asset prompts for one or all asset types.

    Args:
        asset_type: If provided, return only that asset's prompt. If None, return all.

    Returns:
        A dictionary mapping asset type names to prompt dictionaries.

    Raises:
        ValueError: If asset_type is not recognized.
    """
    if asset_type is not None:
        if asset_type not in _ASSET_PROMPTS:
            raise ValueError(f"Unknown asset type '{asset_type}'. Available: {list_asset_types()}")
        return {asset_type: dict(_ASSET_PROMPTS[asset_type])}
    return {k: dict(v) for k, v in _ASSET_PROMPTS.items()}
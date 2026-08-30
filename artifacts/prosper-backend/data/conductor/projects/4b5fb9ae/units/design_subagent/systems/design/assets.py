"""
Asset manifest for Flappy Orbit.
Lists all required sprites and sounds with fallback defaults.
"""

ASSETS = {
    "sprites": {
        "player": {
            "path": "assets/sprites/satellite.png",
            "fallback": "assets/sprites/satellite_fallback.png",
            "required": True,
        },
        "asteroid": {
            "path": "assets/sprites/asteroid.png",
            "fallback": "assets/sprites/asteroid_fallback.png",
            "required": True,
        },
        "background": {
            "path": "assets/sprites/space_bg.png",
            "fallback": "assets/sprites/space_bg_fallback.png",
            "required": True,
        },
        "ground": {
            "path": "assets/sprites/ground.png",
            "fallback": "assets/sprites/ground_fallback.png",
            "required": True,
        },
    },
    "sounds": {
        "tap": {
            "path": "assets/sounds/tap.wav",
            "fallback": "assets/sounds/tap_fallback.wav",
            "required": True,
        },
        "score": {
            "path": "assets/sounds/score.wav",
            "fallback": "assets/sounds/score_fallback.wav",
            "required": True,
        },
        "hit": {
            "path": "assets/sounds/hit.wav",
            "fallback": "assets/sounds/hit_fallback.wav",
            "required": True,
        },
    },
}

def validate_assets(asset_manifest=None):
    """Check that all required assets are present and have fallbacks."""
    manifest = asset_manifest or ASSETS
    errors = []
    for category in ("sprites", "sounds"):
        if category not in manifest:
            errors.append(f"Missing category: {category}")
            continue
        for name, info in manifest[category].items():
            if not info.get("path"):
                errors.append(f"{category}.{name} missing path")
            if info.get("required") and not info.get("fallback"):
                errors.append(f"{category}.{name} required but no fallback")
    return errors

def get_asset_list():
    """Return a flat list of all asset paths (primary and fallback)."""
    paths = []
    for category in ("sprites", "sounds"):
        for name, info in ASSETS[category].items():
            paths.append(info["path"])
            if info.get("fallback"):
                paths.append(info["fallback"])
    return paths
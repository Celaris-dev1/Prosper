from typing import Dict, Optional
from .models import ColorPalette, HudLayout, Typography, AssetPrompt, DesignSpec

# Registry of design specs per genre
_DESIGN_SPECS: Dict[str, DesignSpec] = {
    "platformer": DesignSpec(
        genre="platformer",
        palette=ColorPalette(
            primary="#FFD700",  # gold
            secondary="#FF6347",  # tomato
            accent="#00CED1",  # dark turquoise
            background="#1E90FF",  # dodger blue
            text="#FFFFFF",
            ui="#FFD700"
        ),
        hud=HudLayout(
            position="top-left",
            elements=["health", "score", "coins"],
            style="minimal"
        ),
        typography=Typography(
            font_family="Arial, sans-serif",
            font_size=16,
            font_weight="bold",
            color="#FFFFFF"
        ),
        asset_prompts=AssetPrompt(
            character="A small hero with a cape, pixel art style",
            environment="Floating platforms in a bright sky, clouds, and sun",
            ui="Simple icons for health, score, and coins",
            effects="Sparkles when collecting coins, dust when landing"
        )
    ),
    "shooter": DesignSpec(
        genre="shooter",
        palette=ColorPalette(
            primary="#FF4500",  # orange red
            secondary="#2F4F4F",  # dark slate gray
            accent="#00FF00",  # lime
            background="#000000",
            text="#FFFFFF",
            ui="#FF4500"
        ),
        hud=HudLayout(
            position="bottom-left",
            elements=["health", "ammo", "score"],
            style="military"
        ),
        typography=Typography(
            font_family="Courier New, monospace",
            font_size=14,
            font_weight="normal",
            color="#00FF00"
        ),
        asset_prompts=AssetPrompt(
            character="Soldier with futuristic armor, realistic style",
            environment="Dark industrial corridors with neon lights",
            ui="Tactical HUD with health bars and ammo counters",
            effects="Explosions, muzzle flashes, and smoke"
        )
    ),
    "rpg": DesignSpec(
        genre="rpg",
        palette=ColorPalette(
            primary="#8B4513",  # saddle brown
            secondary="#DAA520",  # goldenrod
            accent="#800080",  # purple
            background="#2E8B57",  # sea green
            text="#F5F5DC",  # beige
            ui="#8B4513"
        ),
        hud=HudLayout(
            position="bottom-center",
            elements=["health", "mana", "inventory", "quest"],
            style="fantasy"
        ),
        typography=Typography(
            font_family="Georgia, serif",
            font_size=18,
            font_weight="normal",
            color="#F5F5DC"
        ),
        asset_prompts=AssetPrompt(
            character="Hero with sword and shield, medieval fantasy style",
            environment="Lush forests, ancient ruins, and castles",
            ui="Ornate frames with health and mana orbs",
            effects="Magic spells, glowing runes, and particle effects"
        )
    ),
    "puzzle": DesignSpec(
        genre="puzzle",
        palette=ColorPalette(
            primary="#FF69B4",  # hot pink
            secondary="#00BFFF",  # deep sky blue
            accent="#FFD700",  # gold
            background="#F0F8FF",  # alice blue
            text="#333333",
            ui="#FF69B4"
        ),
        hud=HudLayout(
            position="top-center",
            elements=["score", "moves", "timer"],
            style="clean"
        ),
        typography=Typography(
            font_family="Verdana, sans-serif",
            font_size=20,
            font_weight="normal",
            color="#333333"
        ),
        asset_prompts=AssetPrompt(
            character="Cute animals or geometric shapes",
            environment="Colorful abstract backgrounds with patterns",
            ui="Simple icons for score and moves",
            effects="Confetti, sparkles, and smooth transitions"
        )
    )
}

def get_design_spec(genre: str) -> Optional[DesignSpec]:
    """Return the design spec for a given genre, or None if not found."""
    return _DESIGN_SPECS.get(genre.lower())

def get_all_genres() -> list[str]:
    """Return list of supported genres."""
    return list(_DESIGN_SPECS.keys())

def generate_asset_prompt(genre: str, asset_type: str) -> Optional[str]:
    """Generate a specific asset prompt for a genre and asset type."""
    spec = get_design_spec(genre)
    if not spec:
        return None
    prompts = spec.asset_prompts
    asset_map = {
        "character": prompts.character,
        "environment": prompts.environment,
        "ui": prompts.ui,
        "effects": prompts.effects
    }
    return asset_map.get(asset_type.lower())
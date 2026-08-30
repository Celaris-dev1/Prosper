from typing import Dict, Optional
from .models import ColorPalette, HUDLayout, Typography, AssetPrompt, DesignPackage

SUPPORTED_GENRES = {"sci-fi", "space-opera", "cyberpunk", "military", "exploration"}

DEFAULT_GENRE = "sci-fi"

# Define design specs for each genre
GENRE_SPECS = {
    "sci-fi": {
        "palette": ColorPalette(
            primary="#00d4ff",
            secondary="#1a1a2e",
            accent="#ff6b35",
            background="#0a0a0f",
            text="#e0e0e0",
            danger="#ff2e2e",
            success="#00ff88",
            warning="#ffcc00"
        ),
        "hud": HUDLayout(
            health_bar={"x": 0.1, "y": 0.9, "width": 0.3, "height": 0.05},
            shield_bar={"x": 0.1, "y": 0.85, "width": 0.3, "height": 0.05},
            armor_bar={"x": 0.1, "y": 0.8, "width": 0.3, "height": 0.05},
            hull_bar={"x": 0.1, "y": 0.75, "width": 0.3, "height": 0.05},
            weapon_status={"x": 0.7, "y": 0.9, "width": 0.2, "height": 0.05},
            minimap={"x": 0.8, "y": 0.1, "width": 0.15, "height": 0.15},
            target_info={"x": 0.5, "y": 0.1, "width": 0.3, "height": 0.1},
            message_log={"x": 0.1, "y": 0.1, "width": 0.3, "height": 0.2}
        ),
        "typography": Typography(
            font_family="Orbitron",
            base_size=16,
            heading_size=32,
            subheading_size=24,
            body_size=14,
            small_size=12,
            weights={"regular": 400, "bold": 700}
        ),
        "asset_style": "sci-fi, futuristic, clean lines, neon accents, high-tech"
    },
    "space-opera": {
        "palette": ColorPalette(
            primary="#ffd700",
            secondary="#2c1a4d",
            accent="#ff6b6b",
            background="#1a0a2e",
            text="#f0e6ff",
            danger="#ff2e2e",
            success="#00ff88",
            warning="#ffcc00"
        ),
        "hud": HUDLayout(
            health_bar={"x": 0.1, "y": 0.9, "width": 0.3, "height": 0.05},
            shield_bar={"x": 0.1, "y": 0.85, "width": 0.3, "height": 0.05},
            armor_bar={"x": 0.1, "y": 0.8, "width": 0.3, "height": 0.05},
            hull_bar={"x": 0.1, "y": 0.75, "width": 0.3, "height": 0.05},
            weapon_status={"x": 0.7, "y": 0.9, "width": 0.2, "height": 0.05},
            minimap={"x": 0.8, "y": 0.1, "width": 0.15, "height": 0.15},
            target_info={"x": 0.5, "y": 0.1, "width": 0.3, "height": 0.1},
            message_log={"x": 0.1, "y": 0.1, "width": 0.3, "height": 0.2}
        ),
        "typography": Typography(
            font_family="Cinzel",
            base_size=16,
            heading_size=36,
            subheading_size=28,
            body_size=14,
            small_size=12,
            weights={"regular": 400, "bold": 700}
        ),
        "asset_style": "space opera, epic, ornate, gold and purple, dramatic lighting"
    },
    "cyberpunk": {
        "palette": ColorPalette(
            primary="#ff00ff",
            secondary="#00ffff",
            accent="#ffff00",
            background="#0d0d0d",
            text="#00ff00",
            danger="#ff0000",
            success="#00ff88",
            warning="#ffcc00"
        ),
        "hud": HUDLayout(
            health_bar={"x": 0.1, "y": 0.9, "width": 0.3, "height": 0.05},
            shield_bar={"x": 0.1, "y": 0.85, "width": 0.3, "height": 0.05},
            armor_bar={"x": 0.1, "y": 0.8, "width": 0.3, "height": 0.05},
            hull_bar={"x": 0.1, "y": 0.75, "width": 0.3, "height": 0.05},
            weapon_status={"x": 0.7, "y": 0.9, "width": 0.2, "height": 0.05},
            minimap={"x": 0.8, "y": 0.1, "width": 0.15, "height": 0.15},
            target_info={"x": 0.5, "y": 0.1, "width": 0.3, "height": 0.1},
            message_log={"x": 0.1, "y": 0.1, "width": 0.3, "height": 0.2}
        ),
        "typography": Typography(
            font_family="Share Tech Mono",
            base_size=14,
            heading_size=28,
            subheading_size=20,
            body_size=12,
            small_size=10,
            weights={"regular": 400, "bold": 700}
        ),
        "asset_style": "cyberpunk, neon, dark, glitch, high contrast"
    },
    "military": {
        "palette": ColorPalette(
            primary="#4a7c59",
            secondary="#2f3e46",
            accent="#f4a261",
            background="#1c1c1c",
            text="#e0e0e0",
            danger="#ff2e2e",
            success="#00ff88",
            warning="#ffcc00"
        ),
        "hud": HUDLayout(
            health_bar={"x": 0.1, "y": 0.9, "width": 0.3, "height": 0.05},
            shield_bar={"x": 0.1, "y": 0.85, "width": 0.3, "height": 0.05},
            armor_bar={"x": 0.1, "y": 0.8, "width": 0.3, "height": 0.05},
            hull_bar={"x": 0.1, "y": 0.75, "width": 0.3, "height": 0.05},
            weapon_status={"x": 0.7, "y": 0.9, "width": 0.2, "height": 0.05},
            minimap={"x": 0.8, "y": 0.1, "width": 0.15, "height": 0.15},
            target_info={"x": 0.5, "y": 0.1, "width": 0.3, "height": 0.1},
            message_log={"x": 0.1, "y": 0.1, "width": 0.3, "height": 0.2}
        ),
        "typography": Typography(
            font_family="Rajdhani",
            base_size=16,
            heading_size=30,
            subheading_size=22,
            body_size=14,
            small_size=12,
            weights={"regular": 500, "bold": 700}
        ),
        "asset_style": "military, tactical, rugged, olive green, steel"
    },
    "exploration": {
        "palette": ColorPalette(
            primary="#6c5ce7",
            secondary="#00b894",
            accent="#fdcb6e",
            background="#0a0a1a",
            text="#dfe6e9",
            danger="#ff2e2e",
            success="#00ff88",
            warning="#ffcc00"
        ),
        "hud": HUDLayout(
            health_bar={"x": 0.1, "y": 0.9, "width": 0.3, "height": 0.05},
            shield_bar={"x": 0.1, "y": 0.85, "width": 0.3, "height": 0.05},
            armor_bar={"x": 0.1, "y": 0.8, "width": 0.3, "height": 0.05},
            hull_bar={"x": 0.1, "y": 0.75, "width": 0.3, "height": 0.05},
            weapon_status={"x": 0.7, "y": 0.9, "width": 0.2, "height": 0.05},
            minimap={"x": 0.8, "y": 0.1, "width": 0.15, "height": 0.15},
            target_info={"x": 0.5, "y": 0.1, "width": 0.3, "height": 0.1},
            message_log={"x": 0.1, "y": 0.1, "width": 0.3, "height": 0.2}
        ),
        "typography": Typography(
            font_family="Exo 2",
            base_size=16,
            heading_size=32,
            subheading_size=24,
            body_size=14,
            small_size=12,
            weights={"regular": 400, "bold": 700}
        ),
        "asset_style": "exploration, cosmic, nebula, stars, deep space, wonder"
    }
}

SHIP_CLASSES = ["Frigate", "Destroyer", "Cruiser", "Battleship", "Carrier", "Mother Ship"]

def validate_genre(genre: Optional[str]) -> str:
    """Validate and normalize genre. Returns default if invalid."""
    if genre is None:
        return DEFAULT_GENRE
    genre = genre.strip().lower().replace(" ", "-")
    if genre not in SUPPORTED_GENRES:
        return DEFAULT_GENRE
    return genre

def get_design_package(genre: Optional[str] = None) -> DesignPackage:
    """Get the full design package for a genre."""
    genre = validate_genre(genre)
    spec = GENRE_SPECS[genre]
    # Generate asset prompts for each ship class
    asset_prompts = {}
    for ship_class in SHIP_CLASSES:
        asset_prompts[ship_class] = generate_asset_prompt(ship_class, genre)
    return DesignPackage(
        genre=genre,
        palette=spec["palette"],
        hud=spec["hud"],
        typography=spec["typography"],
        asset_prompts=asset_prompts
    )

def generate_asset_prompt(ship_class: str, genre: Optional[str] = None) -> AssetPrompt:
    """Generate an asset prompt for a ship class in a given genre."""
    genre = validate_genre(genre)
    spec = GENRE_SPECS[genre]
    style = spec["asset_style"]
    # Create a detailed prompt
    prompt = (
        f"High-quality concept art of a {ship_class} class spaceship, "
        f"{style}, detailed, symmetrical, front view, "
        f"clean background, game asset, 4k, octane render"
    )
    negative_prompt = (
        "blurry, low quality, distorted, extra limbs, text, watermark, "
        "photorealistic, modern, contemporary, non-sci-fi"
    )
    return AssetPrompt(prompt=prompt, negative_prompt=negative_prompt, style=style)
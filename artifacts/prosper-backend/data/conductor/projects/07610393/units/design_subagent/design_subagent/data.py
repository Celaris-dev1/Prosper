"""Static design data for supported genres.

Each genre entry contains:
- palette: dict with primary, secondary, accent, background, text
- hud: dict with positions for health, mana, minimap, inventory, etc.
- typography: dict with font_family, base_size, heading_size, weights
- asset_prompts: dict with character, tileset, ui, environment prompts
"""

GENRES = {
    "fantasy": {
        "palette": {
            "primary": "#4a2c6d",
            "secondary": "#8b5e3c",
            "accent": "#d4af37",
            "background": "#1a1a2e",
            "text": "#f5e6c8",
        },
        "hud": {
            "health_bar": {"x": 20, "y": 20, "width": 200, "height": 20},
            "mana_bar": {"x": 20, "y": 50, "width": 200, "height": 20},
            "minimap": {"x": "right", "y": 20, "width": 150, "height": 150},
            "inventory": {"x": "right", "y": "bottom", "width": 300, "height": 100},
            "quest_log": {"x": "left", "y": "bottom", "width": 250, "height": 150},
        },
        "typography": {
            "font_family": "Cinzel, serif",
            "base_size": 16,
            "heading_size": 28,
            "weights": {"normal": 400, "bold": 700},
        },
        "asset_prompts": {
            "character": "Fantasy hero with ornate armor, glowing runes, medieval fantasy style, high detail",
            "tileset": "Fantasy forest tileset with ancient ruins, mossy stones, magical flora, 32x32 pixel art",
            "ui": "Fantasy UI panel with gold trim, leather texture, ornate borders, medieval scroll style",
            "environment": "Mystical forest with glowing crystals, ancient castle in background, ethereal lighting",
        },
    },
    "sci-fi": {
        "palette": {
            "primary": "#00b4d8",
            "secondary": "#0077b6",
            "accent": "#ff6b6b",
            "background": "#0b0c10",
            "text": "#e0e0e0",
        },
        "hud": {
            "health_bar": {"x": 20, "y": 20, "width": 180, "height": 18},
            "mana_bar": {"x": 20, "y": 48, "width": 180, "height": 18},
            "minimap": {"x": "right", "y": 20, "width": 160, "height": 160},
            "inventory": {"x": "right", "y": "bottom", "width": 320, "height": 90},
            "quest_log": {"x": "left", "y": "bottom", "width": 240, "height": 140},
        },
        "typography": {
            "font_family": "Orbitron, sans-serif",
            "base_size": 14,
            "heading_size": 24,
            "weights": {"normal": 400, "bold": 700},
        },
        "asset_prompts": {
            "character": "Sci-fi soldier with sleek exosuit, neon accents, futuristic weapon, high-tech style",
            "tileset": "Sci-fi space station tileset with metallic panels, holographic displays, 32x32 pixel art",
            "ui": "Sci-fi HUD with holographic elements, neon glow, angular shapes, transparent panels",
            "environment": "Futuristic cityscape with flying vehicles, neon lights, space station in orbit",
        },
    },
    "horror": {
        "palette": {
            "primary": "#2d1b1b",
            "secondary": "#4a2c2c",
            "accent": "#8b0000",
            "background": "#0d0d0d",
            "text": "#c0c0c0",
        },
        "hud": {
            "health_bar": {"x": 20, "y": 20, "width": 160, "height": 16},
            "mana_bar": {"x": 20, "y": 46, "width": 160, "height": 16},
            "minimap": {"x": "right", "y": 20, "width": 120, "height": 120},
            "inventory": {"x": "right", "y": "bottom", "width": 280, "height": 80},
            "quest_log": {"x": "left", "y": "bottom", "width": 220, "height": 120},
        },
        "typography": {
            "font_family": "Creepster, cursive",
            "base_size": 18,
            "heading_size": 32,
            "weights": {"normal": 400, "bold": 700},
        },
        "asset_prompts": {
            "character": "Horror monster with twisted limbs, glowing eyes, tattered clothing, dark atmosphere",
            "tileset": "Abandoned asylum tileset with blood stains, broken furniture, flickering lights, 32x32 pixel art",
            "ui": "Horror UI with rusted metal, blood splatters, cracked glass, eerie glow",
            "environment": "Dark forest with fog, twisted trees, abandoned cabin, moonlight shadows",
        },
    },
    "cyberpunk": {
        "palette": {
            "primary": "#ff00ff",
            "secondary": "#00ffff",
            "accent": "#ffff00",
            "background": "#0a0a0a",
            "text": "#ffffff",
        },
        "hud": {
            "health_bar": {"x": 20, "y": 20, "width": 200, "height": 20},
            "mana_bar": {"x": 20, "y": 50, "width": 200, "height": 20},
            "minimap": {"x": "right", "y": 20, "width": 150, "height": 150},
            "inventory": {"x": "right", "y": "bottom", "width": 300, "height": 100},
            "quest_log": {"x": "left", "y": "bottom", "width": 250, "height": 150},
        },
        "typography": {
            "font_family": "Share Tech Mono, monospace",
            "base_size": 16,
            "heading_size": 26,
            "weights": {"normal": 400, "bold": 700},
        },
        "asset_prompts": {
            "character": "Cyberpunk hacker with neon jacket, cybernetic implants, augmented reality visor",
            "tileset": "Cyberpunk city tileset with neon signs, rainy streets, holographic billboards, 32x32 pixel art",
            "ui": "Cyberpunk UI with neon glow, glitch effects, digital readouts, holographic panels",
            "environment": "Rain-soaked neon city, towering skyscrapers, flying cars, dark alleys",
        },
    },
    "medieval": {
        "palette": {
            "primary": "#5c4033",
            "secondary": "#8b7355",
            "accent": "#c0a060",
            "background": "#2b1d0e",
            "text": "#f0e6d2",
        },
        "hud": {
            "health_bar": {"x": 20, "y": 20, "width": 180, "height": 18},
            "mana_bar": {"x": 20, "y": 48, "width": 180, "height": 18},
            "minimap": {"x": "right", "y": 20, "width": 140, "height": 140},
            "inventory": {"x": "right", "y": "bottom", "width": 280, "height": 90},
            "quest_log": {"x": "left", "y": "bottom", "width": 230, "height": 130},
        },
        "typography": {
            "font_family": "Goudy Bookletter 1911, serif",
            "base_size": 15,
            "heading_size": 24,
            "weights": {"normal": 400, "bold": 700},
        },
        "asset_prompts": {
            "character": "Medieval knight with chainmail, shield, sword, castle background, realistic style",
            "tileset": "Medieval village tileset with cobblestone, wooden houses, market stalls, 32x32 pixel art",
            "ui": "Medieval UI with wood grain, iron rivets, parchment texture, heraldic symbols",
            "environment": "Medieval kingdom with castle, farmland, forest, distant mountains",
        },
    },
    "post-apocalyptic": {
        "palette": {
            "primary": "#6b6b6b",
            "secondary": "#4a4a4a",
            "accent": "#ff6600",
            "background": "#1a1a1a",
            "text": "#d0d0d0",
        },
        "hud": {
            "health_bar": {"x": 20, "y": 20, "width": 170, "height": 18},
            "mana_bar": {"x": 20, "y": 48, "width": 170, "height": 18},
            "minimap": {"x": "right", "y": 20, "width": 130, "height": 130},
            "inventory": {"x": "right", "y": "bottom", "width": 290, "height": 85},
            "quest_log": {"x": "left", "y": "bottom", "width": 240, "height": 120},
        },
        "typography": {
            "font_family": "Special Elite, monospace",
            "base_size": 16,
            "heading_size": 28,
            "weights": {"normal": 400, "bold": 700},
        },
        "asset_prompts": {
            "character": "Wasteland survivor with gas mask, leather armor, makeshift weapon, dusty environment",
            "tileset": "Ruined city tileset with collapsed buildings, rubble, overgrown vegetation, 32x32 pixel art",
            "ui": "Post-apocalyptic UI with rusted metal, duct tape, scratched glass, warning signs",
            "environment": "Desolate wasteland with abandoned cars, ruined skyscrapers, sandstorms",
        },
    },
    "steampunk": {
        "palette": {
            "primary": "#8b4513",
            "secondary": "#a0522d",
            "accent": "#ffd700",
            "background": "#2f1b0e",
            "text": "#f5deb3",
        },
        "hud": {
            "health_bar": {"x": 20, "y": 20, "width": 190, "height": 20},
            "mana_bar": {"x": 20, "y": 50, "width": 190, "height": 20},
            "minimap": {"x": "right", "y": 20, "width": 145, "height": 145},
            "inventory": {"x": "right", "y": "bottom", "width": 310, "height": 95},
            "quest_log": {"x": "left", "y": "bottom", "width": 260, "height": 140},
        },
        "typography": {
            "font_family": "IM Fell English, serif",
            "base_size": 16,
            "heading_size": 26,
            "weights": {"normal": 400, "bold": 700},
        },
        "asset_prompts": {
            "character": "Steampunk inventor with brass goggles, leather vest, mechanical arm, gears",
            "tileset": "Steampunk city tileset with brass pipes, clockwork mechanisms, steam vents, 32x32 pixel art",
            "ui": "Steampunk UI with brass frames, gears, rivets, leather texture, Victorian style",
            "environment": "Victorian city with airships, steam engines, cobblestone streets, gas lamps",
        },
    },
    "mythical": {
        "palette": {
            "primary": "#1e90ff",
            "secondary": "#6a5acd",
            "accent": "#ffd700",
            "background": "#0a0a2e",
            "text": "#f0f8ff",
        },
        "hud": {
            "health_bar": {"x": 20, "y": 20, "width": 200, "height": 20},
            "mana_bar": {"x": 20, "y": 50, "width": 200, "height": 20},
            "minimap": {"x": "right", "y": 20, "width": 150, "height": 150},
            "inventory": {"x": "right", "y": "bottom", "width": 300, "height": 100},
            "quest_log": {"x": "left", "y": "bottom", "width": 250, "height": 150},
        },
        "typography": {
            "font_family": "MedievalSharp, cursive",
            "base_size": 17,
            "heading_size": 30,
            "weights": {"normal": 400, "bold": 700},
        },
        "asset_prompts": {
            "character": "Mythical creature like a dragon or phoenix, glowing aura, ancient runes, epic scale",
            "tileset": "Mythical realm tileset with floating islands, waterfalls, ancient temples, 32x32 pixel art",
            "ui": "Mythical UI with celestial motifs, gold filigree, glowing crystals, divine light",
            "environment": "Celestial realm with clouds, mountains, waterfalls, mythical beasts",
        },
    },
}

DEFAULT_GENRE = "fantasy"

def get_genre_data(genre: str) -> dict:
    """Return genre data, falling back to default if unknown."""
    if not isinstance(genre, str) or not genre.strip():
        return GENRES[DEFAULT_GENRE]
    return GENRES.get(genre.strip().lower(), GENRES[DEFAULT_GENRE])
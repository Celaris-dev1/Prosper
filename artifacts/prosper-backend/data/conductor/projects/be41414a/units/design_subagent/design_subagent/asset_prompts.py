"""Asset prompt generation for AI image tools."""
from typing import Dict
from .genres import SUPPORTED_GENRES, SUPPORTED_ASSET_TYPES

PROMPT_TEMPLATES: Dict[str, Dict[str, str]] = {
    "fantasy": {
        "character": "A heroic {genre} character, detailed armor, magical aura, epic fantasy style",
        "environment": "A vast {genre} landscape, ancient ruins, mystical forests, high fantasy art",
        "item": "A legendary {genre} artifact, glowing runes, ornate design, fantasy item",
        "ui": "A {genre} user interface, medieval borders, parchment textures, fantasy HUD",
    },
    "sci-fi": {
        "character": "A futuristic {genre} soldier, sleek armor, neon accents, sci-fi concept art",
        "environment": "A {genre} space station, holographic displays, distant planets, sci-fi environment",
        "item": "A high-tech {genre} gadget, glowing circuits, metallic finish, sci-fi item",
        "ui": "A {genre} user interface, holographic panels, clean lines, sci-fi HUD",
    },
    "horror": {
        "character": "A terrifying {genre} creature, shadowy, bloodstained, horror art",
        "environment": "A dark {genre} setting, abandoned asylum, fog, horror environment",
        "item": "A cursed {genre} object, rusty, ominous, horror item",
        "ui": "A {genre} user interface, distorted text, dark red accents, horror HUD",
    },
    "cyberpunk": {
        "character": "A cybernetic {genre} character, neon tattoos, chrome implants, cyberpunk art",
        "environment": "A rainy {genre} city, neon signs, skyscrapers, cyberpunk environment",
        "item": "A digital {genre} device, holographic interface, neon glow, cyberpunk item",
        "ui": "A {genre} user interface, glitch effects, neon colors, cyberpunk HUD",
    },
    "steampunk": {
        "character": "A Victorian {genre} inventor, brass goggles, leather gear, steampunk art",
        "environment": "A {genre} airship, gears, steam, Victorian architecture, steampunk environment",
        "item": "A mechanical {genre} device, brass and copper, intricate gears, steampunk item",
        "ui": "A {genre} user interface, brass frames, clockwork elements, steampunk HUD",
    },
    "post-apocalyptic": {
        "character": "A rugged {genre} survivor, makeshift armor, dusty, post-apocalyptic art",
        "environment": "A ruined {genre} city, overgrown, desolate, post-apocalyptic environment",
        "item": "A salvaged {genre} tool, rusted, improvised, post-apocalyptic item",
        "ui": "A {genre} user interface, scratched metal, faded colors, post-apocalyptic HUD",
    },
}


def get_asset_prompt(genre: str, asset_type: str) -> str:
    """Generate an asset prompt for a given genre and asset type."""
    if genre not in SUPPORTED_GENRES:
        raise ValueError(f"Unsupported genre: {genre}. Supported: {sorted(SUPPORTED_GENRES)}")
    if asset_type not in SUPPORTED_ASSET_TYPES:
        raise ValueError(f"Unsupported asset type: {asset_type}. Supported: {sorted(SUPPORTED_ASSET_TYPES)}")
    template = PROMPT_TEMPLATES[genre][asset_type]
    return template.format(genre=genre)
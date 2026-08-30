"""Genre-aware asset prompt templates for the design subagent."""

# Define asset prompt templates for each genre.
# These are used to generate prompts for AI image generation or manual art direction.
# Each entry contains templates for:
# - character: main character sprite
# - enemy: enemy sprite
# - background: environment background
# - ui_panel: UI panel texture
# - icon: icon/button

GENRE_ASSET_PROMPTS = {
    "fantasy": {
        "character": "A heroic fantasy character, detailed armor, magical aura, vibrant colors, high fantasy style",
        "enemy": "A menacing fantasy monster, dark scales, glowing eyes, epic battle scene",
        "background": "A lush fantasy landscape, ancient ruins, floating islands, dramatic sky",
        "ui_panel": "Ornate fantasy UI panel, gold trim, leather texture, magical runes",
        "icon": "Fantasy icon, sword and shield, glowing gem, intricate details",
    },
    "sci_fi": {
        "character": "A futuristic sci-fi soldier, sleek armor, neon accents, holographic elements",
        "enemy": "A robotic alien creature, metallic body, red glowing core, futuristic battlefield",
        "background": "A distant planet surface, starships, neon city lights, space station",
        "ui_panel": "Sleek sci-fi UI panel, holographic blue, angular shapes, data readouts",
        "icon": "Sci-fi icon, laser gun, energy cell, circuit patterns",
    },
    "cyberpunk": {
        "character": "A cyberpunk hacker, neon cybernetic implants, leather jacket, rain-soaked city",
        "enemy": "A cybernetic enforcer, chrome body, neon tattoos, dark alley",
        "background": "A neon-lit cyberpunk city, towering skyscrapers, holographic ads, rain",
        "ui_panel": "Cyberpunk UI panel, neon pink and cyan, glitch effects, digital noise",
        "icon": "Cyberpunk icon, skull with neon wires, hacking terminal, cybernetic eye",
    },
    "post_apocalyptic": {
        "character": "A rugged survivor, makeshift armor, gas mask, wasteland background",
        "enemy": "A mutated creature, exposed bones, toxic waste, ruined city",
        "background": "A desolate wasteland, ruined buildings, sandstorms, rusty vehicles",
        "ui_panel": "Rusty post-apocalyptic UI panel, scratched metal, duct tape, warning signs",
        "icon": "Post-apocalyptic icon, rusty gear, skull with bullet hole, radiation symbol",
    },
    "steampunk": {
        "character": "A steampunk adventurer, brass goggles, leather vest, mechanical arm",
        "enemy": "A clockwork automaton, brass and copper, steam vents, Victorian factory",
        "background": "A Victorian-era city with airships, steam engines, brass pipes, gas lamps",
        "ui_panel": "Steampunk UI panel, brass and copper, gears, rivets, leather binding",
        "icon": "Steampunk icon, pocket watch, gear, steam engine, compass",
    },
}

def get_asset_prompts(genre: str) -> dict:
    """Return asset prompt templates for a given genre.

    Args:
        genre: The genre key.

    Returns:
        A dictionary of asset prompt templates.

    Raises:
        KeyError: If the genre is not supported.
    """
    if genre not in GENRE_ASSET_PROMPTS:
        raise KeyError(f"Unsupported genre: {genre}. Supported genres: {list(GENRE_ASSET_PROMPTS.keys())}")
    return GENRE_ASSET_PROMPTS[genre]
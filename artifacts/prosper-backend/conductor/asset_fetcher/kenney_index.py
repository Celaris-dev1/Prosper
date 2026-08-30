# Kenney asset pack index
# Maps keywords to Kenney pack slugs
# Updated with current Kenney.nl URLs (2026)

# 3D pack index — used when the requested asset_type is a model (3d).
# These packs ship real GLB/OBJ meshes (glTF is Godot/Phaser-friendly).
# Verified HTTP 200 (2026-08-11):
#   - space-kit          150×  ships, characters, weapons, turrets, CC0, glTF
#   - blaster-kit         includes sci-fi weapons
#   - modular-characters  rigged/posing characters
#   - blocky-characters   blocky characters
#   - cube-pets           low-poly critters
# Audio index — used when the requested asset_type is sfx/sound/audio.
# desert-shooter-pack ships 40 CC0 OGG sound effects (shoot/explosion/coin/
# jump/hurt/select/move). MUSIC is deliberately NOT here: Kenney has no music
# pack, so a music request falls through to OGA (which has real track libraries).
KENNEY_INDEX_AUDIO = {
    "sfx": "desert-shooter-pack",
    "sound": "desert-shooter-pack",
    "shoot": "desert-shooter-pack",
    "laser": "desert-shooter-pack",
    "gun": "desert-shooter-pack",
    "explosion": "desert-shooter-pack",
    "coin": "desert-shooter-pack",
    "jump": "desert-shooter-pack",
    "hurt": "desert-shooter-pack",
    "hit": "desert-shooter-pack",
    "select": "desert-shooter-pack",
    "click": "desert-shooter-pack",
    "move": "desert-shooter-pack",
    "powerup": "desert-shooter-pack",
    "weapon": "desert-shooter-pack",
}

KENNEY_INDEX_3D = {
    # Ships (space) — Space Kit has actual spaceship GLBs
    "spaceship": "space-kit",
    "space_ship": "space-kit",
    "starship": "space-kit",
    "ship": "space-kit",
    "frigate": "space-kit",
    "destroyer": "space-kit",
    "cruiser": "space-kit",
    "battleship": "space-kit",
    "carrier": "space-kit",
    "mothership": "space-kit",
    "space": "space-kit",
    "planet": "space-kit",
    "sattelite": "space-kit",
    "satellite": "space-kit",
    "station": "space-kit",
    "turret": "space-kit",
    "monorail": "space-kit",
    # Space Kit's actual ship meshes are named craft_*.glb, so "ship" terms
    # (spaceship already covered above) plus "craft" route to the same pack.
    # "fighter" (singular) is what 2D shooter hints call a ship.
    "craft": "space-kit",
    "fighter": "space-kit",

    # Weapons — Blaster Kit has sci-fi guns
    "weapon": "blaster-kit",
    "blaster": "blaster-kit",
    "gun": "blaster-kit",
    "laser_gun": "blaster-kit",
    "laser": "blaster-kit",
    "rifle": "blaster-kit",
    "pistol": "blaster-kit",
    "sci_fi_weapon": "blaster-kit",

    # Characters — real rigged/posable character GLBs (blocky-characters ships
    # Models/GLB format/character-*.glb; modular-characters is 2D-only PNG)
    "character": "blocky-characters",
    "characters": "blocky-characters",
    "player_character": "blocky-characters",
    "humanoid": "blocky-characters",
    "npc": "blocky-characters",
    "person": "blocky-characters",
    "blocky_character": "blocky-characters",
    "blocky": "blocky-characters",
    "pet": "cube-pets",
    "critter": "cube-pets",
    "cube_pet": "cube-pets",

    # Vehicles — Car Kit ships 50 GLB/OBJ/FBX transport meshes
    "tank": "car-kit",
    "vehicle": "car-kit",
    "car": "car-kit",
    "truck": "car-kit",
    "racing": "car-kit",
    "racer": "car-kit",
    "transport": "car-kit",
}

KENNEY_INDEX = {
    # Space Shooter - covers all Celaris ship classes
    "spaceship": "modular-space-kit",
    "frigate": "modular-space-kit",
    "destroyer": "modular-space-kit",
    "cruiser": "modular-space-kit",
    "battleship": "modular-space-kit",
    "carrier": "modular-space-kit",
    "mothership": "modular-space-kit",
    "asteroid": "modular-space-kit",
    "space": "modular-space-kit",
    "shooter": "modular-space-kit",
    # Space / sky background assets (design prompts like "background stars",
    # "starfield", "nebula clouds") — the space art pack ships these as sprites.
    "star": "modular-space-kit",
    "stars": "modular-space-kit",
    "nebula": "modular-space-kit",
    "starfield": "modular-space-kit",
    "background": "modular-space-kit",

    # Platformer assets
    "platformer": "platformer-kit",
    "platform": "platformer-kit",
    "tile": "platformer-kit",
    "character": "tiny-dungeon",
    "player": "tiny-dungeon",
    "enemy": "tiny-dungeon",
    "dungeon": "tiny-dungeon",
    "fantasy": "tiny-dungeon",
    "rpg": "tiny-dungeon",

    # Tycoon / Isometric assets (tiny-town ships isometric buildings/town tiles)
    "tycoon": "tiny-town",
    "building": "tiny-town",
    "house": "tiny-town",
    "city": "city-kit-suburban",
    "urban": "city-kit-suburban",

    # Shooter assets (desert-shooter-pack ships PNG/Weapons/* sprites + OGG sfx)
    "weapon": "desert-shooter-pack",
    "gun": "desert-shooter-pack",
    "bullet": "desert-shooter-pack",
    "shooter": "desert-shooter-pack",
    "tank": "desert-shooter-pack",

    # Racing assets
    "racing": "racing-pack",
    "racer": "racing-pack",
    "car": "racing-pack",
    "vehicle": "racing-pack",
    "track": "racing-pack",

    # Nature assets
    "nature": "nature-kit",
    "tree": "nature-kit",
    "plant": "nature-kit",
    "grass": "nature-kit",

    # UI assets
    "ui": "ui-pack",
    "button": "ui-pack",
    "icon": "ui-pack",
    "menu": "ui-pack",

    # Robot assets
    "robot": "robot-kit",
    "mech": "robot-kit",
    "drone": "robot-kit",

    # RTS assets
    "rts": "rts-pack",
    "unit": "rts-pack",
    "base": "rts-pack",

    # Open world assets (new-platformer-pack ships terrain tiles/trees)
    "open": "new-platformer-pack",
    "world": "new-platformer-pack",
    "terrain": "new-platformer-pack",

    # Common game elements
    "coin": "game-icons",
    "gem": "game-icons",
    "powerup": "game-icons",
    "explosion": "particle-pack",
    "effect": "particle-pack",
    "particle": "particle-pack",

    # Audio — packs that ship CC0 OGG music/sfx tracks
    "sfx": "desert-shooter-pack",
    "sound": "desert-shooter-pack",
    "audio": "desert-shooter-pack",
    "music": "desert-shooter-pack",
    "laser": "desert-shooter-pack",
    "shoot": "desert-shooter-pack",
    "explosion_sfx": "desert-shooter-pack",
    "hit": "desert-shooter-pack",
    "jump": "desert-shooter-pack",
    "coin_pickup": "desert-shooter-pack",
}
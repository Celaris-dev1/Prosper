"""
Curated CC0 asset kits — deterministic, genre-matched asset sets.

The tiered keyword router (asset_router.route_asset) is a fuzzy search: for a
2D platformer it resolved "platform" to Kenney's 3D platformer-kit, "player" /
"enemy" to the top-down tiny-dungeon pack, and sent "spike hazard" to an
unrelated OpenGameArt night-raider sprite (project 4d48e4b7: 2 of 5 assets
sourced, both wrong-looking). When a genre has a known-good CC0 pack we map the
design's asset roles straight onto that pack's files instead — one pack
download, consistent art style, real animation frames and matching SFX.

A kit returns entries in the router's ``sourced`` shape, so the rest of the
pipeline (builder copy -> manifest.json -> catalog injection -> merger asset
wiring -> play gate) is unchanged. Hints the kit can't place fall through to
the router.
"""
from __future__ import annotations

import io
import re
import struct
import zipfile
from functools import lru_cache
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

_PACK_PAGE = "https://kenney.nl/assets/{slug}"

# role -> (hint-match words, [(entity_id, pack path, type, usage note)])
_PLATFORMER_ROLES: Dict[str, Tuple[Tuple[str, ...], List[Tuple[str, str, str, str]]]] = {
    "player": (("player", "hero", "character", "runner", "adventurer", "avatar"), [
        ("player_idle", "Sprites/Characters/Default/character_beige_idle.png", "sprite", "player standing frame"),
        ("player_walk_a", "Sprites/Characters/Default/character_beige_walk_a.png", "sprite", "player walk animation frame 1"),
        ("player_walk_b", "Sprites/Characters/Default/character_beige_walk_b.png", "sprite", "player walk animation frame 2"),
        ("player_jump", "Sprites/Characters/Default/character_beige_jump.png", "sprite", "player in-air frame"),
        ("player_hit", "Sprites/Characters/Default/character_beige_hit.png", "sprite", "player hurt frame"),
    ]),
    "enemy": (("enemy", "slime", "blob", "patrol", "monster", "creature", "foe"), [
        ("enemy_walk_a", "Sprites/Enemies/Default/slime_normal_walk_a.png", "sprite", "patrolling enemy frame 1"),
        ("enemy_walk_b", "Sprites/Enemies/Default/slime_normal_walk_b.png", "sprite", "patrolling enemy frame 2"),
        ("enemy_flat", "Sprites/Enemies/Default/slime_normal_flat.png", "sprite", "enemy squashed (stomped)"),
    ]),
    "coin": (("coin", "collectible", "pickup", "gem", "treasure"), [
        ("coin", "Sprites/Tiles/Default/coin_gold.png", "sprite", "collectible coin"),
        ("coin_side", "Sprites/Tiles/Default/coin_gold_side.png", "sprite", "coin spin frame (edge-on)"),
    ]),
    "hazard": (("spike", "hazard", "trap", "danger"), [
        ("spikes", "Sprites/Tiles/Default/spikes.png", "sprite", "spike hazard tile (kills/hurts on touch)"),
    ]),
    "terrain": (("platform", "tile", "ground", "grass", "terrain", "block", "floor"), [
        ("ground_top", "Sprites/Tiles/Default/terrain_grass_block_top.png", "sprite", "ground surface tile"),
        ("ground_fill", "Sprites/Tiles/Default/terrain_grass_block_center.png", "sprite", "ground fill tile (below surface)"),
        ("platform_left", "Sprites/Tiles/Default/terrain_grass_horizontal_left.png", "sprite", "floating platform left cap"),
        ("platform_mid", "Sprites/Tiles/Default/terrain_grass_horizontal_middle.png", "sprite", "floating platform middle"),
        ("platform_right", "Sprites/Tiles/Default/terrain_grass_horizontal_right.png", "sprite", "floating platform right cap"),
    ]),
    "background": (("background", "sky", "parallax", "cloud", "hill", "backdrop"), [
        ("background", "Sprites/Backgrounds/Default/background_color_hills.png", "sprite", "background tile (repeat horizontally)"),
        ("background_sky", "Sprites/Backgrounds/Default/background_solid_sky.png", "sprite", "plain sky fill"),
    ]),
    "goal": (("goal", "flag", "exit", "finish", "checkpoint"), [
        ("flag_a", "Sprites/Tiles/Default/flag_green_a.png", "sprite", "level-end flag frame 1"),
        ("flag_b", "Sprites/Tiles/Default/flag_green_b.png", "sprite", "level-end flag frame 2"),
    ]),
    "hud": (("heart", "lives", "life", "health", "hud"), [
        ("hud_heart", "Sprites/Tiles/Default/hud_heart.png", "sprite", "HUD life icon (full)"),
        ("hud_heart_empty", "Sprites/Tiles/Default/hud_heart_empty.png", "sprite", "HUD life icon (lost)"),
    ]),
    "sfx": (("sfx", "sound", "audio", "jump sound", "coin sound"), [
        ("sfx_jump", "Sounds/sfx_jump.ogg", "sfx", "play on jump"),
        ("sfx_coin", "Sounds/sfx_coin.ogg", "sfx", "play on coin pickup"),
        ("sfx_hurt", "Sounds/sfx_hurt.ogg", "sfx", "play when the player is hurt"),
        ("sfx_bump", "Sounds/sfx_bump.ogg", "sfx", "play on stomping an enemy"),
        ("sfx_select", "Sounds/sfx_select.ogg", "sfx", "play on menu start"),
    ]),
}

# Top-down action family (space shooter / shmup / twin-stick). Entity ids keep
# the words the play gate's shooter probe looks for (player/ship, enemy,
# laser, meteor).
_SPACE_ROLES: Dict[str, Tuple[Tuple[str, ...], List[Tuple[str, str, str, str]]]] = {
    "player": (("player", "ship", "hero", "fighter", "spaceship", "avatar"), [
        ("player_ship", "PNG/playerShip1_blue.png", "sprite", "player ship (faces up)"),
        ("player_ship_damaged", "PNG/Damage/playerShip1_damage2.png", "sprite", "player ship damage overlay"),
        ("player_shield", "PNG/Effects/shield1.png", "sprite", "shield bubble drawn over the player"),
        ("thruster", "PNG/Effects/fire08.png", "sprite", "engine flame under the player ship"),
    ]),
    "enemy": (("enemy", "alien", "ufo", "invader", "drone", "foe", "boss"), [
        ("enemy_fighter", "PNG/Enemies/enemyBlack1.png", "sprite", "basic enemy (faces down)"),
        ("enemy_scout", "PNG/Enemies/enemyRed2.png", "sprite", "fast enemy"),
        ("enemy_heavy", "PNG/Enemies/enemyGreen4.png", "sprite", "tough enemy (more HP)"),
        ("enemy_ufo", "PNG/ufoRed.png", "sprite", "bonus UFO / boss"),
    ]),
    "projectile": (("laser", "bullet", "shot", "projectile", "missile", "weapon"), [
        ("laser_player", "PNG/Lasers/laserBlue01.png", "sprite", "player shot"),
        ("laser_enemy", "PNG/Lasers/laserRed01.png", "sprite", "enemy shot"),
        ("laser_hit", "PNG/Lasers/laserBlue08.png", "sprite", "shot impact flash"),
    ]),
    "hazard": (("meteor", "asteroid", "rock", "debris", "hazard"), [
        ("meteor_big", "PNG/Meteors/meteorBrown_big1.png", "sprite", "large meteor (splits)"),
        ("meteor_med", "PNG/Meteors/meteorBrown_med1.png", "sprite", "medium meteor"),
        ("meteor_small", "PNG/Meteors/meteorBrown_small1.png", "sprite", "small meteor"),
    ]),
    "pickup": (("powerup", "power-up", "pickup", "collectible", "star", "upgrade"), [
        ("powerup_bolt", "PNG/Power-ups/powerupBlue_bolt.png", "sprite", "weapon upgrade pickup"),
        ("powerup_shield", "PNG/Power-ups/powerupGreen_shield.png", "sprite", "shield pickup"),
        ("powerup_star", "PNG/Power-ups/star_gold.png", "sprite", "score pickup"),
    ]),
    "background": (("background", "space", "stars", "starfield", "backdrop"), [
        ("background", "Backgrounds/darkPurple.png", "sprite", "space background tile (repeat, scroll vertically)"),
        ("background_alt", "Backgrounds/blue.png", "sprite", "alternate space background tile"),
        ("star_particle", "PNG/Effects/star1.png", "sprite", "twinkle/particle star"),
    ]),
    "effect": (("explosion", "fire", "effect", "blast"), [
        ("explosion", "PNG/Effects/fire17.png", "sprite", "explosion puff"),
    ]),
    "hud": (("lives", "life", "health", "hud"), [
        ("hud_life", "PNG/UI/playerLife1_blue.png", "sprite", "HUD life icon"),
    ]),
    "sfx": (("sfx", "sound", "audio"), [
        ("sfx_laser", "Bonus/sfx_laser1.ogg", "sfx", "play when the player fires"),
        ("sfx_enemy_laser", "Bonus/sfx_laser2.ogg", "sfx", "play when an enemy fires"),
        ("sfx_explode", "Bonus/sfx_zap.ogg", "sfx", "play when something is destroyed"),
        ("sfx_powerup", "Bonus/sfx_shieldUp.ogg", "sfx", "play on pickup"),
        ("sfx_hurt", "Bonus/sfx_shieldDown.ogg", "sfx", "play when the player is hit"),
        ("sfx_lose", "Bonus/sfx_lose.ogg", "sfx", "play on game over"),
        ("sfx_select", "Bonus/sfx_twoTone.ogg", "sfx", "play on menu start"),
    ]),
}

# Match-3 / tile puzzles (seed: Gem Cascade). Sounds come from Interface Sounds.
_PUZZLE_ROLES: Dict[str, Tuple[Tuple[str, ...], List[Tuple[str, str, str, str]]]] = {
    "tile": (("tile", "gem", "jewel", "colour", "color", "element", "candy", "block", "piece"), [
        ("tile_blue", "PNG/Default/element_blue_square.png", "sprite", "blue gem tile"),
        ("tile_green", "PNG/Default/element_green_square.png", "sprite", "green gem tile"),
        ("tile_grey", "PNG/Default/element_grey_square.png", "sprite", "grey gem tile"),
        ("tile_purple", "PNG/Default/element_purple_square.png", "sprite", "purple gem tile"),
        ("tile_red", "PNG/Default/element_red_square.png", "sprite", "red gem tile"),
        ("tile_yellow", "PNG/Default/element_yellow_square.png", "sprite", "yellow gem tile"),
    ]),
    "background": (("background", "board", "bg", "panel"), [
        ("background", "PNG/Default/element_purple_rectangle.png", "sprite", "board/background tile (tint it dark)"),
    ]),
    "effect": (("particle", "puff", "sparkle", "clear", "effect"), [
        ("particle", "PNG/Default/particleStar.png", "sprite", "match particle puff"),
    ]),
}
_UI_SFX_ROLES: Dict[str, Tuple[Tuple[str, ...], List[Tuple[str, str, str, str]]]] = {
    "sfx": (("sfx", "sound", "audio"), [
        ("sfx_match", "Audio/pluck_001.ogg", "sfx", "play on a match"),
        ("sfx_drop", "Audio/drop_001.ogg", "sfx", "play when tiles fall"),
        ("sfx_select", "Audio/select_003.ogg", "sfx", "play on select / swap / menu start"),
        ("sfx_win", "Audio/confirmation_002.ogg", "sfx", "play on level clear / win"),
        ("sfx_lose", "Audio/error_006.ogg", "sfx", "play on game over"),
    ]),
}

# Zelda-like dungeon crawlers (seed: Dungeon Delve). Kenney Tiny Dungeon has no
# hearts or explosions: life shows as potions, hits as white slash marks.
_DUNGEON_ROLES: Dict[str, Tuple[Tuple[str, ...], List[Tuple[str, str, str, str]]]] = {
    "player": (("player", "hero", "character", "knight", "adventurer", "avatar"), [
        ("player_character", "Tiles/tile_0097.png", "sprite", "knight player character"),
    ]),
    "enemy": (("enemy", "slime", "bat", "skeleton", "spider", "boss", "monster", "goblin", "creature"), [
        ("enemy_slime", "Tiles/tile_0108.png", "sprite", "slime enemy"),
        ("enemy_bat", "Tiles/tile_0120.png", "sprite", "bat enemy"),
        ("enemy_spider", "Tiles/tile_0122.png", "sprite", "spider enemy"),
        ("enemy_boss", "Tiles/tile_0110.png", "sprite", "red demon boss (scale it up)"),
    ]),
    "weapon": (("sword", "weapon", "attack", "blade"), [
        ("sword", "Tiles/tile_0104.png", "sprite", "sword swing sprite"),
    ]),
    "terrain": (("floor", "wall", "dungeon", "tile", "room", "terrain", "map"), [
        ("floor_floor", "Tiles/tile_0048.png", "sprite", "floor tile under every walkable cell"),
        ("floor_floor_02", "Tiles/tile_0049.png", "sprite", "floor tile variant"),
        ("floor_floor_03", "Tiles/tile_0051.png", "sprite", "floor tile variant"),
        ("wall_tile", "Tiles/tile_0040.png", "sprite", "stone brick wall tile"),
    ]),
    "props": (("door", "chest", "stairs", "exit", "treasure", "key"), [
        ("door_open", "Tiles/tile_0045.png", "sprite", "open wooden door"),
        ("door_locked", "Tiles/tile_0033.png", "sprite", "locked door (needs the key)"),
        ("chest", "Tiles/tile_0089.png", "sprite", "closed treasure chest"),
        ("chest_open", "Tiles/tile_0090.png", "sprite", "opened treasure chest"),
        ("stairs", "Tiles/tile_0039.png", "sprite", "stairs to the next floor"),
        ("key_gold", "Tiles/tile_0102.png", "sprite", "key (tint it gold 0xffd700)"),
    ]),
    "pickup": (("coin", "potion", "item", "pickup", "loot", "health"), [
        ("coin", "Tiles/tile_0101.png", "sprite", "coin pickup"),
    ]),
    "hud": (("heart", "hud", "health", "life", "lives"), [
        ("potion_life", "Tiles/tile_0115.png", "sprite", "full life icon (red potion)"),
        ("potion_empty", "Tiles/tile_0113.png", "sprite", "empty life icon (grey potion)"),
    ]),
    "effect": (("explosion", "effect", "particle", "hit", "slash"), [
        ("explosion", "Tiles/tile_0062.png", "sprite", "hit/slash effect"),
    ]),
}
_DUNGEON_SFX_ROLES: Dict[str, Tuple[Tuple[str, ...], List[Tuple[str, str, str, str]]]] = {
    "sfx": (("sfx", "sound", "audio"), [
        ("sfx_sword", "Audio/bong_001.ogg", "sfx", "play on sword attack"),
        ("sfx_hit", "Audio/glass_001.ogg", "sfx", "play when something takes damage"),
        ("sfx_pickup", "Audio/drop_001.ogg", "sfx", "play on item pickup"),
        ("sfx_select", "Audio/select_001.ogg", "sfx", "play on menu select"),
        ("sfx_door", "Audio/open_001.ogg", "sfx", "play on door open"),
        ("sfx_death", "Audio/error_001.ogg", "sfx", "play on player death"),
        ("sfx_win", "Audio/confirmation_001.ogg", "sfx", "play on victory"),
    ]),
}

KITS: Dict[str, Dict[str, Any]] = {
    "platformer": {
        "pack": "new-platformer-pack",
        "pack_name": "Kenney New Platformer Pack",
        "roles": _PLATFORMER_ROLES,
        # A platformer needs these whatever the design listed.
        "always": ("player", "enemy", "coin", "hazard", "terrain", "background", "hud", "sfx", "goal"),
    },
    "top_down_action": {
        "pack": "space-shooter-remastered",
        "pack_name": "Kenney Space Shooter Remastered",
        "roles": _SPACE_ROLES,
        "always": ("player", "enemy", "projectile", "hazard", "pickup", "background", "effect", "hud", "sfx"),
    },
}

KITS["grid_puzzle"] = {
    "pack": "puzzle-pack-1",
    "pack_name": "Kenney Puzzle Pack",
    "roles": _PUZZLE_ROLES,
    "sfx_pack": "interface-sounds",
    "sfx_pack_name": "Kenney Interface Sounds",
    "sfx_roles": _UI_SFX_ROLES,
    "always": ("tile", "background", "effect", "sfx"),
}

KITS["top_down_adventure"] = {
    "pack": "tiny-dungeon",
    "pack_name": "Kenney Tiny Dungeon",
    "roles": _DUNGEON_ROLES,
    "sfx_pack": "interface-sounds",
    "sfx_pack_name": "Kenney Interface Sounds",
    "sfx_roles": _DUNGEON_SFX_ROLES,
    "always": ("player", "enemy", "weapon", "terrain", "props", "pickup", "hud", "effect", "sfx"),
}

# physics_toy: from the seed template's own assets (matched by content)
_PHYSICS_ROLES: Dict[str, Tuple[Tuple[str, ...], List[Tuple[str, str, str, str]]]] = {
    "kit": (('block', 'wood', 'stone', 'glass', 'alien', 'enemy', 'projectile', 'ball', 'plank', 'background', 'slingshot', 'ground'), [
        ('background', 'PNG/Backgrounds/colored_land.png', 'sprite', 'background'),
        ('debris_stone', 'PNG/Debris/debrisStone_1.png', 'sprite', 'debris stone'),
        ('debris_wood', 'PNG/Debris/debrisWood_1.png', 'sprite', 'debris wood'),
        ('element_glass', 'PNG/Glass elements/elementGlass047.png', 'sprite', 'element glass'),
        ('element_stone', 'PNG/Stone elements/elementStone047.png', 'sprite', 'element stone'),
        ('element_wood', 'PNG/Wood elements/elementWood047.png', 'sprite', 'element wood'),
        ('enemy_alien', 'PNG/Aliens/alienGreen_square.png', 'sprite', 'enemy alien'),
        ('explosion', 'PNG/Explosive elements/elementExplosive001.png', 'sprite', 'explosion'),
        ('glass_large', 'PNG/Glass elements/elementGlass019.png', 'sprite', 'glass large'),
        ('glass_large_damaged', 'PNG/Glass elements/elementGlass040.png', 'sprite', 'glass large damaged'),
        ('glass_med', 'PNG/Glass elements/elementGlass010.png', 'sprite', 'glass med'),
        ('glass_med_damaged', 'PNG/Glass elements/elementGlass048.png', 'sprite', 'glass med damaged'),
        ('glass_small', 'PNG/Glass elements/elementGlass012.png', 'sprite', 'glass small'),
        ('glass_small_damaged', 'PNG/Glass elements/elementGlass044.png', 'sprite', 'glass small damaged'),
        ('ground', 'PNG/Other/dirt.png', 'sprite', 'ground'),
        ('projectile', 'PNG/Aliens/alienBlue_round.png', 'sprite', 'projectile'),
        ('slingshot', 'PNG/Other/rock.png', 'sprite', 'slingshot'),
        ('star_empty', 'PNG/Other/starBronze.png', 'sprite', 'star empty'),
        ('star_filled', 'PNG/Other/starGold.png', 'sprite', 'star filled'),
        ('stone_large', 'PNG/Stone elements/elementStone039.png', 'sprite', 'stone large'),
        ('stone_large_damaged', 'PNG/Stone elements/elementStone034.png', 'sprite', 'stone large damaged'),
        ('stone_med', 'PNG/Stone elements/elementStone009.png', 'sprite', 'stone med'),
        ('stone_med_damaged', 'PNG/Stone elements/elementStone044.png', 'sprite', 'stone med damaged'),
        ('stone_small', 'PNG/Stone elements/elementStone010.png', 'sprite', 'stone small'),
        ('stone_small_damaged', 'PNG/Stone elements/elementStone043.png', 'sprite', 'stone small damaged'),
        ('trajectory_dot', 'PNG/Other/starBronze.png', 'sprite', 'trajectory dot'),
        ('wood_large', 'PNG/Wood elements/elementWood038.png', 'sprite', 'wood large'),
        ('wood_large_damaged', 'PNG/Wood elements/elementWood049.png', 'sprite', 'wood large damaged'),
        ('wood_med', 'PNG/Wood elements/elementWood011.png', 'sprite', 'wood med'),
        ('wood_med_damaged', 'PNG/Wood elements/elementWood043.png', 'sprite', 'wood med damaged'),
        ('wood_small', 'PNG/Wood elements/elementWood009.png', 'sprite', 'wood small'),
        ('wood_small_damaged', 'PNG/Wood elements/elementWood044.png', 'sprite', 'wood small damaged'),
    ]),
}
_PHYSICS_SFX: Dict[str, Tuple[Tuple[str, ...], List[Tuple[str, str, str, str]]]] = {
    "sfx": (("sfx", "sound", "audio"), [
        ('sfx_break', 'Audio/glass_001.ogg', "sfx", 'sfx break'),
        ('sfx_die', 'Audio/error_001.ogg', "sfx", 'sfx die'),
        ('sfx_hit', 'Audio/confirmation_001.ogg', "sfx", 'sfx hit'),
        ('sfx_launch', 'Audio/select_003.ogg', "sfx", 'sfx launch'),
        ('sfx_lose', 'Audio/error_005.ogg', "sfx", 'sfx lose'),
        ('sfx_music', 'Audio/bong_001.ogg', "sfx", 'sfx music'),
        ('sfx_powerup', 'Audio/drop_001.ogg', "sfx", 'sfx powerup'),
        ('sfx_release', 'Audio/select_004.ogg', "sfx", 'sfx release'),
        ('sfx_select', 'Audio/select_001.ogg', "sfx", 'sfx select'),
        ('sfx_win', 'Audio/confirmation_003.ogg', "sfx", 'sfx win'),
    ]),
}
KITS['physics_toy'] = {"pack": 'physics-assets', "pack_name": 'Kenney Physics Assets', "roles": _PHYSICS_ROLES, "sfx_pack": "interface-sounds", "sfx_pack_name": "Kenney Interface Sounds", "sfx_roles": _PHYSICS_SFX, "always": ("kit", "sfx")}

# wave_defense: from the seed template's own assets (matched by content)
_TOWER_ROLES: Dict[str, Tuple[Tuple[str, ...], List[Tuple[str, str, str, str]]]] = {
    "kit": (('tower', 'turret', 'enemy', 'tank', 'path', 'grass', 'pad', 'projectile', 'explosion', 'map', 'tile'), [
        ('enemy_boss', 'PNG/Default size/towerDefense_tile271.png', 'sprite', 'enemy boss'),
        ('enemy_brown', 'PNG/Default size/towerDefense_tile247.png', 'sprite', 'enemy brown'),
        ('enemy_green', 'PNG/Default size/towerDefense_tile245.png', 'sprite', 'enemy green'),
        ('enemy_grey', 'PNG/Default size/towerDefense_tile248.png', 'sprite', 'enemy grey'),
        ('enemy_red', 'PNG/Default size/towerDefense_tile246.png', 'sprite', 'enemy red'),
        ('enemy_tank_green', 'PNG/Default size/towerDefense_tile268.png', 'sprite', 'enemy tank green'),
        ('enemy_tank_sand', 'PNG/Default size/towerDefense_tile269.png', 'sprite', 'enemy tank sand'),
        ('explosion_1', 'PNG/Default size/towerDefense_tile019.png', 'sprite', 'explosion 1'),
        ('explosion_2', 'PNG/Default size/towerDefense_tile020.png', 'sprite', 'explosion 2'),
        ('explosion_3', 'PNG/Default size/towerDefense_tile021.png', 'sprite', 'explosion 3'),
        ('fire_1', 'PNG/Default size/towerDefense_tile295.png', 'sprite', 'fire 1'),
        ('fire_2', 'PNG/Default size/towerDefense_tile296.png', 'sprite', 'fire 2'),
        ('fire_3', 'PNG/Default size/towerDefense_tile297.png', 'sprite', 'fire 3'),
        ('fire_4', 'PNG/Default size/towerDefense_tile298.png', 'sprite', 'fire 4'),
        ('projectile_bullet', 'PNG/Default size/towerDefense_tile272.png', 'sprite', 'projectile bullet'),
        ('projectile_rocket', 'PNG/Default size/towerDefense_tile251.png', 'sprite', 'projectile rocket'),
        ('projectile_shell', 'PNG/Default size/towerDefense_tile274.png', 'sprite', 'projectile shell'),
        ('tank_turret_green', 'PNG/Default size/towerDefense_tile249.png', 'sprite', 'tank turret green'),
        ('tank_turret_sand', 'PNG/Default size/towerDefense_tile250.png', 'sprite', 'tank turret sand'),
        ('tile_build_pad', 'PNG/Default size/towerDefense_tile038.png', 'sprite', 'tile build pad'),
        ('tile_bush_a', 'PNG/Default size/towerDefense_tile130.png', 'sprite', 'tile bush a'),
        ('tile_bush_b', 'PNG/Default size/towerDefense_tile131.png', 'sprite', 'tile bush b'),
        ('tile_dirt_path', 'PNG/Default size/towerDefense_tile050.png', 'sprite', 'tile dirt path'),
        ('tile_grass', 'PNG/Default size/towerDefense_tile024.png', 'sprite', 'tile grass'),
        ('tile_rock_a', 'PNG/Default size/towerDefense_tile135.png', 'sprite', 'tile rock a'),
        ('tile_rock_b', 'PNG/Default size/towerDefense_tile136.png', 'sprite', 'tile rock b'),
        ('tower_base', 'PNG/Default size/towerDefense_tile181.png', 'sprite', 'tower base'),
        ('turret_cannon', 'PNG/Default size/towerDefense_tile205.png', 'sprite', 'turret cannon'),
        ('turret_frost', 'PNG/Default size/towerDefense_tile206.png', 'sprite', 'turret frost'),
        ('turret_gun', 'PNG/Default size/towerDefense_tile203.png', 'sprite', 'turret gun'),
    ]),
}
_TOWER_SFX: Dict[str, Tuple[Tuple[str, ...], List[Tuple[str, str, str, str]]]] = {
    "sfx": (("sfx", "sound", "audio"), [
        ('sfx_click', 'Audio/click_001.ogg', "sfx", 'sfx click'),
        ('sfx_confirm', 'Audio/confirmation_001.ogg', "sfx", 'sfx confirm'),
        ('sfx_explode', 'Audio/glass_001.ogg', "sfx", 'sfx explode'),
        ('sfx_gold', 'Audio/drop_001.ogg', "sfx", 'sfx gold'),
        ('sfx_select', 'Audio/select_001.ogg', "sfx", 'sfx select'),
        ('sfx_upgrade', 'Audio/maximize_002.ogg', "sfx", 'sfx upgrade'),
    ]),
}
KITS['wave_defense'] = {"pack": 'tower-defense-top-down', "pack_name": 'Kenney Tower Defense (top-down)', "roles": _TOWER_ROLES, "sfx_pack": "interface-sounds", "sfx_pack_name": "Kenney Interface Sounds", "sfx_roles": _TOWER_SFX, "always": ("kit", "sfx")}

# racing: from the seed template's own assets (matched by content)
_RACING_ROLES: Dict[str, Tuple[Tuple[str, ...], List[Tuple[str, str, str, str]]]] = {
    "kit": (('car', 'road', 'track', 'grass', 'cone', 'barrier', 'tyre', 'finish', 'racer'), [
        ('ai_car', 'PNG/Cars/car_red_1.png', 'sprite', 'ai car'),
        ('ai_car2', 'PNG/Cars/car_yellow_1.png', 'sprite', 'ai car2'),
        ('ai_car3', 'PNG/Cars/car_black_1.png', 'sprite', 'ai car3'),
        ('background', 'PNG/Tiles/Grass/land_grass11.png', 'sprite', 'background'),
        ('barrier', 'PNG/Objects/barrier_red_race.png', 'sprite', 'barrier'),
        ('checkpoint', 'PNG/Objects/arrow_white.png', 'sprite', 'checkpoint'),
        ('cone', 'PNG/Objects/cone_straight.png', 'sprite', 'cone'),
        ('dust_particle', 'PNG/Objects/tires_white.png', 'sprite', 'dust particle'),
        ('finish_flag', 'PNG/Objects/arrow_yellow.png', 'sprite', 'finish flag'),
        ('grass_tile', 'PNG/Tiles/Grass/land_grass04.png', 'sprite', 'grass tile'),
        ('hud_best_lap', 'PNG/Objects/arrow_white.png', 'sprite', 'hud best lap'),
        ('hud_lap', 'PNG/Cars/car_blue_small_1.png', 'sprite', 'hud lap'),
        ('hud_minimap', 'PNG/Objects/arrow_white.png', 'sprite', 'hud minimap'),
        ('hud_position', 'PNG/Objects/arrow_white.png', 'sprite', 'hud position'),
        ('hud_timer', 'PNG/Objects/arrow_white.png', 'sprite', 'hud timer'),
        ('player_car', 'PNG/Cars/car_blue_1.png', 'sprite', 'player car'),
        ('road_corner_tl', 'PNG/Tiles/Asphalt road/road_asphalt05.png', 'sprite', 'road corner tl'),
        ('road_finish_h', 'PNG/Tiles/Asphalt road/road_asphalt43.png', 'sprite', 'road finish h'),
        ('road_finish_v', 'PNG/Tiles/Asphalt road/road_asphalt42.png', 'sprite', 'road finish v'),
        ('road_straight_h', 'PNG/Tiles/Asphalt road/road_asphalt02.png', 'sprite', 'road straight h'),
        ('road_straight_v', 'PNG/Tiles/Asphalt road/road_asphalt01.png', 'sprite', 'road straight v'),
        ('skid_particle', 'PNG/Objects/skidmark_long_1.png', 'sprite', 'skid particle'),
    ]),
}
_RACING_SFX: Dict[str, Tuple[Tuple[str, ...], List[Tuple[str, str, str, str]]]] = {
    "sfx": (("sfx", "sound", "audio"), [
        ('sfx_crash', 'Audio/click_001.ogg', "sfx", 'sfx crash'),
        ('sfx_engine', 'Audio/drop_001.ogg', "sfx", 'sfx engine'),
        ('sfx_horn', 'Audio/click_002.ogg', "sfx", 'sfx horn'),
        ('sfx_select', 'Audio/select_001.ogg', "sfx", 'sfx select'),
    ]),
}
KITS['racing'] = {"pack": 'racing-pack', "pack_name": 'Kenney Racing Pack', "roles": _RACING_ROLES, "sfx_pack": "interface-sounds", "sfx_pack_name": "Kenney Interface Sounds", "sfx_roles": _RACING_SFX, "always": ("kit", "sfx")}

# turn_based: from the seed template's own assets (matched by content);
# cards from the Playing Cards pack, tokens/dice/panels from the Boardgame pack
_CARD_ROLES: Dict[str, Tuple[Tuple[str, ...], List[Tuple[str, str, str, str]]]] = {
    'kit': (('card', 'deck', 'hand', 'suit', 'joker'), [
        ('card_back', 'PNG/Cards (large)/card_back.png', 'sprite', 'card back'),
        ('card_club_10', 'PNG/Cards (large)/card_clubs_10.png', 'sprite', 'card club 10'),
        ('card_club_5', 'PNG/Cards (large)/card_clubs_05.png', 'sprite', 'card club 5'),
        ('card_club_a', 'PNG/Cards (large)/card_clubs_A.png', 'sprite', 'card club a'),
        ('card_club_k', 'PNG/Cards (large)/card_clubs_K.png', 'sprite', 'card club k'),
        ('card_diamond_10', 'PNG/Cards (large)/card_diamonds_10.png', 'sprite', 'card diamond 10'),
        ('card_diamond_5', 'PNG/Cards (large)/card_diamonds_05.png', 'sprite', 'card diamond 5'),
        ('card_diamond_a', 'PNG/Cards (large)/card_diamonds_A.png', 'sprite', 'card diamond a'),
        ('card_diamond_k', 'PNG/Cards (large)/card_diamonds_K.png', 'sprite', 'card diamond k'),
        ('card_empty', 'PNG/Cards (large)/card_empty.png', 'sprite', 'card empty'),
        ('card_heart_10', 'PNG/Cards (large)/card_hearts_10.png', 'sprite', 'card heart 10'),
        ('card_heart_5', 'PNG/Cards (large)/card_hearts_05.png', 'sprite', 'card heart 5'),
        ('card_heart_a', 'PNG/Cards (large)/card_hearts_A.png', 'sprite', 'card heart a'),
        ('card_heart_k', 'PNG/Cards (large)/card_hearts_K.png', 'sprite', 'card heart k'),
        ('card_joker', 'PNG/Cards (large)/card_joker_black.png', 'sprite', 'card joker'),
        ('card_spade_10', 'PNG/Cards (large)/card_spades_10.png', 'sprite', 'card spade 10'),
        ('card_spade_5', 'PNG/Cards (large)/card_spades_05.png', 'sprite', 'card spade 5'),
        ('card_spade_a', 'PNG/Cards (large)/card_spades_A.png', 'sprite', 'card spade a'),
        ('card_spade_k', 'PNG/Cards (large)/card_spades_K.png', 'sprite', 'card spade k'),
    ]),
}
_CARD_BOARD_ROLES: Dict[str, Tuple[Tuple[str, ...], List[Tuple[str, str, str, str]]]] = {
    'board': (('chip', 'token', 'dice', 'die', 'piece', 'board', 'panel', 'enemy', 'player'), [
        ('background', 'PNG/Cards/cardBack_red1.png', 'sprite', 'background'),
        ('card_slot', 'PNG/Cards/cardBack_blue1.png', 'sprite', 'card slot'),
        ('enemy_die', 'PNG/Dice/dieRed1.png', 'sprite', 'enemy die'),
        ('enemy_die_boss', 'PNG/Dice/dieRed_border6.png', 'sprite', 'enemy die boss'),
        ('intent_attack', 'PNG/Dice/dieWhite1.png', 'sprite', 'intent attack'),
        ('intent_block', 'PNG/Dice/dieWhite_border1.png', 'sprite', 'intent block'),
        ('intent_buff', 'PNG/Dice/dieWhite_border3.png', 'sprite', 'intent buff'),
        ('player_energy', 'PNG/Chips/chipBlue.png', 'sprite', 'player energy'),
        ('player_health', 'PNG/Chips/chipRedWhite.png', 'sprite', 'player health'),
        ('reward_card_1', 'PNG/Cards/cardBack_green1.png', 'sprite', 'reward card 1'),
        ('reward_card_2', 'PNG/Cards/cardBack_red2.png', 'sprite', 'reward card 2'),
        ('reward_card_3', 'PNG/Cards/cardBack_blue2.png', 'sprite', 'reward card 3'),
        ('sfx_attack', 'Bonus/dieThrow1.ogg', 'sprite', 'sfx attack'),
        ('sfx_block', 'Bonus/chipsCollide1.ogg', 'sprite', 'sfx block'),
        ('sfx_card_play', 'Bonus/cardSlide1.ogg', 'sprite', 'sfx card play'),
        ('sfx_draw', 'Bonus/cardSlide2.ogg', 'sprite', 'sfx draw'),
        ('sfx_enemy_hit', 'Bonus/chipsCollide2.ogg', 'sprite', 'sfx enemy hit'),
        ('sfx_heal', 'Bonus/cardPlace1.ogg', 'sprite', 'sfx heal'),
        ('sfx_select', 'Bonus/dieShuffle1.ogg', 'sprite', 'sfx select'),
    ]),
}
_CARD_SFX: Dict[str, Tuple[Tuple[str, ...], List[Tuple[str, str, str, str]]]] = {
    'sfx': (('sfx', 'sound', 'audio'), [
        ('sfx_end_turn', 'Audio/confirmation_001.ogg', 'sfx', 'sfx end turn'),
        ('sfx_lose', 'Audio/error_008.ogg', 'sfx', 'sfx lose'),
        ('sfx_win', 'Audio/confirmation_004.ogg', 'sfx', 'sfx win'),
    ]),
}
KITS['turn_based'] = {"pack": 'playing-cards-pack', "pack_name": 'Kenney Playing Cards Pack', "roles": _CARD_ROLES, "extra_packs": (('boardgame-pack', 'Kenney Boardgame Pack', _CARD_BOARD_ROLES),), "sfx_pack": "interface-sounds", "sfx_pack_name": "Kenney Interface Sounds", "sfx_roles": _CARD_SFX, "always": ("kit", "board", "sfx")}

# kits are keyed by core-loop family (conductor.game_families)
KITS["side_view"] = KITS["platformer"]

_BROWSER_2D = ("phaser", "javascript", "js", "web", "html", "pixi", "canvas")


def kit_for(genre: str, platform: str) -> Optional[Dict[str, Any]]:
    """The curated kit for this genre on a 2D browser platform, if any."""
    g = (genre or "").lower().strip()
    p = (platform or "").lower()
    if g not in KITS:
        from conductor.game_families import family_of
        g = family_of(g)
    # "threejs" contains "js": a 3D platform must not match the 2D list, or a three.js racer gets flat PNG car sprites
    if "three" in p or "3d" in p or "godot" in p:
        return None
    if g in KITS and (not p or any(t in p for t in _BROWSER_2D)):
        return KITS[g]
    return None


@lru_cache(maxsize=4)
def _pack_zip(slug: str) -> Optional[bytes]:
    from .kenney_fetcher import download_zip, extract_download_url, fetch_pack_page
    html = fetch_pack_page(_PACK_PAGE.format(slug=slug))
    url = extract_download_url(html or "")
    return download_zip(url) if url else None


def _png_size(data: bytes) -> Optional[Tuple[int, int]]:
    if data[:8] == b"\x89PNG\r\n\x1a\n" and len(data) >= 24:
        return struct.unpack(">II", data[16:24])
    return None


def _all_roles(kit: Dict[str, Any]) -> Dict[str, Any]:
    extra = {r: v for _, _, roles in kit.get("extra_packs", ()) for r, v in roles.items()}
    return {**kit["roles"], **extra, **kit.get("sfx_roles", {})}


def _roles_for_hints(kit: Dict[str, Any], hints: List[Any]) -> Tuple[List[str], List[Any]]:
    roles, unplaced = [], []
    for h in hints or []:
        name = h if isinstance(h, str) else str(h.get("name", ""))
        blob = re.sub(r"[_\-]+", " ", name.lower())
        hit = next((r for r, (words, _) in _all_roles(kit).items()
                    if any(re.search(rf"\b{re.escape(w)}", blob) for w in words)), None)
        if hit:
            if hit not in roles:
                roles.append(hit)
        else:
            unplaced.append(h)
    for r in kit.get("always", ()):
        if r not in roles:
            roles.append(r)
    return roles, unplaced


def fetch_kit_assets(genre: str, platform: str, hints: List[Any],
                     download_root: Path, brief: str = "") -> Optional[Dict[str, Any]]:
    """Extract the kit files the game needs into ``download_root``.

    Returns {"sourced": [...router-shaped entries...], "unplaced_hints": [...],
    "manifest": [...]} or None when there is no kit or the pack can't be
    fetched (caller falls back to the router)."""
    kit = kit_for(genre, platform)
    if not kit:
        return None
    roles, unplaced = _roles_for_hints(kit, hints)
    # A kit may take its sounds from a second pack (the puzzle pack has none).
    sources = [(kit["pack"], kit["pack_name"], kit["roles"])]
    # ...and its art from more than one pack (cards + board-game tokens).
    sources += list(kit.get("extra_packs", ()))
    if kit.get("sfx_pack"):
        sources.append((kit["sfx_pack"], kit.get("sfx_pack_name", kit["sfx_pack"]), kit.get("sfx_roles", {})))
    sourced, manifest = [], []
    for pack, pack_name, pack_roles in sources:
        try:
            data = _pack_zip(pack)
        except Exception as e:
            print(f"[curated_kits] {pack} download failed: {e}")
            data = None
        if not data:
            if pack == kit["pack"]:
                return None
            continue
        _extract_roles(zipfile.ZipFile(io.BytesIO(data)), pack, pack_name,
                       [r for r in roles if r in pack_roles], pack_roles,
                       download_root, sourced, manifest)
    _brief_hero(brief, hints, download_root, sourced)
    print(f"[curated_kits] {'+'.join(x[0] for x in sources)}: {len(sourced)} files for roles {roles}; "
          f"{len(unplaced)} hint(s) left for the router")
    return {"sourced": sourced, "unplaced_hints": unplaced, "manifest": manifest}


def _brief_hero(brief: str, hints: List[Any], download_root: Path, sourced: list) -> None:
    """The kit has one player (a helmeted figure), so a penguin runner shipped an astronaut. When the brief names a
    character the pipeline can draw (hero_sprites), its frames replace the kit's player frames under the same keys."""
    if not any(e.get("entity_id") == "player_idle" for e in sourced):
        return
    try:
        from .hero_sprites import hero_for, render
        text = " ".join([brief or ""] + [h if isinstance(h, str) else f"{h.get('name', '')} {h.get('prompt', '')}"
                                          for h in hints or []])
        hero = hero_for(text)
        if not hero or hero == "astronaut":
            return
        frames = render(hero, Path(download_root) / "hero")
    except Exception as e:
        print(f"[curated_kits] hero sprites skipped: {e}")
        return
    for e in sourced:
        p = frames.get(e.get("entity_id"))
        if p:
            e.update(local_path=str(p), meta_source="prosper:hero_sprites", meta_pack="Prosper hero sprites",
                     meta_attribution="Prosper (generated)", meta_usage=f"{e.get('meta_usage', '')} ({hero})".strip())
            size = _png_size(Path(p).read_bytes())
            if size:
                e["meta_width"], e["meta_height"] = size
    print(f"[curated_kits] player drawn as {hero}")


def _extract_roles(zf, pack: str, pack_name: str, roles: List[str], pack_roles: Dict[str, Any],
                   download_root: Path, sourced: list, manifest: list) -> None:
    names = set(zf.namelist())
    license_txt = next((n for n in names if n.lower().endswith("license.txt")), None)
    for role in roles:
        for entity_id, member, atype, note in pack_roles[role][1]:
            if member not in names:
                print(f"[curated_kits] {pack}: missing {member}")
                continue
            blob = zf.read(member)
            dest = Path(download_root) / entity_id / Path(member).name
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(blob)
            size = _png_size(blob)
            entry = {
                "entity_id": entity_id,
                "type": atype,
                "local_path": str(dest),
                "meta_source": f"kenney:{pack}",
                "meta_pack": pack_name,
                "meta_license": "CC0",
                "meta_attribution": "Kenney (www.kenney.nl)",
                "meta_role": role,
                "meta_usage": note,
            }
            if size:
                entry["meta_width"], entry["meta_height"] = size
            sourced.append(entry)
            manifest.append({"entity_id": entity_id, "type": atype,
                             "keywords": [role], "format": Path(member).suffix.lstrip(".")})
    if license_txt:
        (Path(download_root) / f"LICENSE-{pack}.txt").write_bytes(zf.read(license_txt))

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
    return {**kit["roles"], **kit.get("sfx_roles", {})}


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
                     download_root: Path) -> Optional[Dict[str, Any]]:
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
    print(f"[curated_kits] {'+'.join(x[0] for x in sources)}: {len(sourced)} files for roles {roles}; "
          f"{len(unplaced)} hint(s) left for the router")
    return {"sourced": sourced, "unplaced_hints": unplaced, "manifest": manifest}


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

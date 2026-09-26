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

KITS: Dict[str, Dict[str, Any]] = {
    "platformer": {
        "pack": "new-platformer-pack",
        "pack_name": "Kenney New Platformer Pack",
        "roles": _PLATFORMER_ROLES,
        # A platformer needs these whatever the design listed.
        "always": ("player", "enemy", "coin", "hazard", "terrain", "background", "hud", "sfx", "goal"),
    },
}

_BROWSER_2D = ("phaser", "javascript", "js", "web", "html", "pixi", "canvas")


def kit_for(genre: str, platform: str) -> Optional[Dict[str, Any]]:
    """The curated kit for this genre on a 2D browser platform, if any."""
    g = (genre or "").lower().strip()
    p = (platform or "").lower()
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


def _roles_for_hints(kit: Dict[str, Any], hints: List[Any]) -> Tuple[List[str], List[Any]]:
    roles, unplaced = [], []
    for h in hints or []:
        name = h if isinstance(h, str) else str(h.get("name", ""))
        blob = re.sub(r"[_\-]+", " ", name.lower())
        hit = next((r for r, (words, _) in kit["roles"].items()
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
    try:
        data = _pack_zip(kit["pack"])
    except Exception as e:
        print(f"[curated_kits] {kit['pack']} download failed: {e}")
        return None
    if not data:
        return None
    roles, unplaced = _roles_for_hints(kit, hints)
    zf = zipfile.ZipFile(io.BytesIO(data))
    names = set(zf.namelist())
    license_txt = next((n for n in names if n.lower().endswith("license.txt")), None)
    sourced, manifest = [], []
    for role in roles:
        for entity_id, member, atype, note in kit["roles"][role][1]:
            if member not in names:
                print(f"[curated_kits] {kit['pack']}: missing {member}")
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
                "meta_source": f"kenney:{kit['pack']}",
                "meta_pack": kit["pack_name"],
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
        (Path(download_root) / f"LICENSE-{kit['pack']}.txt").write_bytes(zf.read(license_txt))
    print(f"[curated_kits] {kit['pack']}: {len(sourced)} files for roles {roles}; "
          f"{len(unplaced)} hint(s) left for the router")
    return {"sourced": sourced, "unplaced_hints": unplaced, "manifest": manifest}

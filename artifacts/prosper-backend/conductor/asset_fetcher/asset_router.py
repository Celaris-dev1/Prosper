"""
Asset Router

Main orchestrator that tries all tiers in sequence.
Registers with game_asset_pipeline.py via the hook.
"""

import os
import re
from pathlib import Path
from typing import Optional, List, Dict, Any
from dataclasses import asdict
from .asset_result import AssetResult, AssetManifest
from .asset_cache import AssetCache
from .kenney_fetcher import fetch_kenney_asset
from .opengameart_fetcher import fetch_oga_asset
from .itch_fetcher import fetch_itch_asset
from .polyhaven_fetcher import fetch_polyhaven_model
from .ambientcg_fetcher import fetch_ambientcg_material
from .asset_credits import AssetCredits


def _convert_to_cc4_format(cc5_result: AssetResult) -> Dict[str, Any]:
    """
    Convert CC5 AssetResult to CC4's expected format.
    CC4 expects: {local_path, metadata with source and license}
    """
    return {
        "local_path": str(cc5_result.file_path),
        "metadata": {
            "source": f"tier_{cc5_result.tier_used}",
            "license": cc5_result.license,
            "attribution": cc5_result.attribution,
            "source_url": cc5_result.source_url,
            "pack_name": cc5_result.pack_name,
        }
    }


# Global manifest for tracking all asset sourcing decisions
_current_manifest = None


_GENRE_HINT = ""          # the build's genre, set by fetch_all_spec_assets before its workers start (they are threads)


def route_asset(entity_id: str, keywords: List[str], asset_type: str) -> Optional[AssetResult]:
    """
    Main router function called by game_asset_pipeline.py.

    Args:
        entity_id: The entity ID this asset is for
        keywords: List of keywords describing the asset
        asset_type: Type of asset ("2D", "3D", etc.)

    Returns:
        AssetResult if found from any tier, None to fall back to generation
    """
    global _current_manifest

    # Initialize manifest if not exists
    if _current_manifest is None:
        _current_manifest = AssetManifest(
            results=[],
            generation_fallbacks=[],
            placeholder_fallbacks=[],
            credits_path=Path("ASSET_CREDITS.md")
        )

    # Tier 1: Check cache first
    cache = AssetCache()
    cached_result = cache.get(entity_id, "cache")
    if cached_result:
        _current_manifest.results.append(cached_result)
        return _convert_to_cc4_format(cached_result)

    if asset_type.lower() in ("material", "texture_pbr"):
        for kw_cand in (keywords or []):
            cand = [kw_cand] if isinstance(kw_cand, str) else list(kw_cand)
            try:
                mat = fetch_ambientcg_material(entity_id, cand, asset_type)
            except Exception as e:
                print(f"[asset_router] ambientcg candidate {cand[:1]} threw: {e}")
                mat = None
            if mat:
                _current_manifest.results.append(mat)
                return _convert_to_cc4_format(mat)
        _current_manifest.generation_fallbacks.append(entity_id)
        return None

    # Tier 1a: Kenney fetcher (handles both 2D sprites and 3D models)
    result = fetch_kenney_asset(entity_id, keywords, asset_type)
    if result:
        # Content gate: Kenney packs sometimes lack the requested object
        # (e.g. no asteroid sprite in modular-space-kit) and the picker falls
        # back to the smallest PNG (cables.png / Sample A.png) which is
        # legally usable but NOT the asset the game asked for. If the picked
        # file's name shares zero word-boundary tokens with the request,
        # treat it as a miss and let OGA (which actually has asteroids,
        # blaster-bolts, starfields) source the real asset.
        _kw_tokens = {w for k in keywords for w in re.sub(r"[_\-]+", " ", k.lower()).split()}
        # Score ONLY the basename — the download directory embeds the entity_id
        # ("probe_asteroid/..."), which would let a mismatched file pass the
        # gate because its parent dir contains the keyword.
        _fbase = Path(result.file_path).name.lower().replace("_", " ").replace("-", " ")
        if _kw_tokens and not any(
                re.search(rf"\b{re.escape(w)}\b", _fbase) for w in _kw_tokens):
            print(f"[asset_router] kenney miss (no keyword signal) for {entity_id} "
                  f"— file {Path(result.file_path).name} has no match on "
                  f"{sorted(_kw_tokens)}; letting OGA try")
            result = None
        else:
            _current_manifest.results.append(result)
            return _convert_to_cc4_format(result)

    # Models: Kenney covers the GLB packs; skip OGA/itch (image-first) for
    # model requests. Audio (sfx/music): OGA has the sound libraries; itch is
    # image-first and its preview-image "downloads" can poison an audio fetch.
    # So itch runs ONLY for 2D sprite requests.
    is_model = asset_type.lower() in ("model", "3d", "3d model", "3d_model")
    is_audio = asset_type.lower() in ("sfx", "music", "sound", "audio")

    if is_model:
        # Tier 1c: the Kenney 3D kit for the genre (ships, cars, platforms, rocks). Poly Haven below only holds scanned real-world
        # props: it turned a space trader's "player ship" into a cassette player and its "star system" into a boombox.
        try:
            from .kit3d_fetcher import fetch_kit3d_model
            from .kenney_fetcher import DOWNLOAD_DIR as _KDL
            for kw_cand in (keywords or []):
                cand = [kw_cand] if isinstance(kw_cand, str) else list(kw_cand)
                kit_hit = fetch_kit3d_model(entity_id, cand, _GENRE_HINT, Path(_KDL))
                if kit_hit:
                    _current_manifest.results.append(kit_hit)
                    return _convert_to_cc4_format(kit_hit)
        except Exception as e:
            print(f"[asset_router] 3D kit lookup skipped for {entity_id}: {e}")
        # Tier 1d: Poly Haven (CC0 real-world props) when Kenney has no match.
        for kw_cand in (keywords or []):
            cand = [kw_cand] if isinstance(kw_cand, str) else list(kw_cand)
            try:
                ph = fetch_polyhaven_model(entity_id, cand, asset_type)
            except Exception as e:
                print(f"[asset_router] polyhaven candidate {cand[:1]} threw: {e}")
                ph = None
            if ph:
                _current_manifest.results.append(ph)
                return _convert_to_cc4_format(ph)

    if not is_model:
        # Tier 1b: OpenGameArt fetcher (covers sprites + audio libraries).
        # Multi-candidate keywords (["laser bolt", "bolt", "laser"]) each do a
        # separate OGA search — pass candidates ONE AT A TIME so a dead search
        # ("laser bolt") fails fast instead of serializing N full searches and
        # blowing the request budget. First working candidate wins.
        worked = None
        for kw_cand in (keywords or [keywords]):
            if not kw_cand:
                continue
            cand_list = [kw_cand] if isinstance(kw_cand, str) else list(kw_cand)
            if not cand_list:
                continue
            try:
                worked = fetch_oga_asset(entity_id, cand_list, asset_type)
            except Exception as e:
                print(f"[asset_router] OGA candidate {cand_list[0][:30]} threw: {e}")
                worked = None
            if worked:
                break
        if worked:
            _current_manifest.results.append(worked)
            return _convert_to_cc4_format(worked)

        # Tier 1c: itch.io fetcher (2D only — image-first)
        if not is_audio:
            result = fetch_itch_asset(entity_id, keywords, asset_type)
            if result:
                _current_manifest.results.append(result)
                return _convert_to_cc4_format(result)

    # Tier 4 (opt-in, PROSPER_ASSET_GEN=1): make it with a local model whose licence passes the policy
    from conductor.asset_gen import router as _gen
    generated = _gen.route(entity_id, keywords, asset_type)
    if generated:
        _current_manifest.results.append(generated)
        return _convert_to_cc4_format(generated)

    # No result from any tier - fall back to generation
    _current_manifest.generation_fallbacks.append(entity_id)
    return None


def get_current_manifest() -> AssetManifest:
    """Get the current build's asset manifest"""
    global _current_manifest
    if _current_manifest is None:
        _current_manifest = AssetManifest(
            results=[],
            generation_fallbacks=[],
            placeholder_fallbacks=[],
            credits_path=Path("ASSET_CREDITS.md")
        )
    return _current_manifest


# Spec-aware asset decomposition.
# genre -> asset type -> concrete per-type terms the game actually needs.
# Mirrors core/asset_router.py's GENRE_ASSET_MAPPING so the LIVE downloader
# (Kenney/OGA/itch/GLB) sources the same "what this genre needs" list.
_MANIFEST_TYPES: Dict[str, Dict[str, List[str]]] = {
    "shooter": {
        "model": ["spaceship", "space station", "planet"],
        "sprite": ["spaceship", "star", "planet", "asteroid", "ui icon"],
        "sfx": ["laser", "explosion", "warp", "engine", "alarm"],
        "music": ["space ambient", "sci-fi", "epic", "combat theme"],
    },
    "mmo": {
        "model": ["spaceship", "frigate", "station", "runebound"],
        "sprite": ["spaceship", "star", "planet", "asteroid", "ui icon"],
        "sfx": ["laser", "explosion", "warp", "engine", "alarm", "levelup"],
        "music": ["space ambient", "sci-fi", "epic", "combat theme", "menu theme"],
    },
    "rpg": {
        "model": ["character", "monster", "tree", "building"],
        "sprite": ["character", "monster", "tile", "forest", "dungeon", "castle", "weapon", "armor"],
        "sfx": ["footstep", "sword", "magic", "heal", "hurt", "death", "chest open"],
        "music": ["fantasy", "medieval", "adventure", "mystery", "battle theme"],
    },
    "platformer": {
        "model": ["character", "level prop"],
        "sprite": ["platform", "tile", "coin", "enemy", "powerup", "background", "character"],
        "sfx": ["jump", "coin collect", "enemy kill", "powerup", "death", "checkpoint"],
        "music": ["upbeat", "happy", "adventure", "retro", "chiptune"],
    },
    "puzzle": {
        "sprite": ["puzzle piece", "tile", "background", "ui element", "button", "icon"],
        "sfx": ["click", "select", "match", "win", "lose", "rotate"],
        "music": ["calm", "relaxing", "ambient", "puzzle theme"],
    },
    "arena_3d": {
        "model": ["crate", "barrel", "pillar", "rock"],
        "material": ["metal floor", "concrete wall"],
        "sfx": ["laser", "explosion", "hit", "pickup"],
        "music": ["synthwave", "combat theme", "electronic"],
    },
    "racing": {
        "model": ["car", "race car", "vehicle", "track prop"],
        "sprite": ["car", "road", "track", "tire", "finish line"],
        "sfx": ["engine", "tire screech", "crash", "gear shift"],
        "music": ["fast", "racing", "electronic", "high energy"],
    },
    "horror": {
        "sprite": ["dark", "shadow", "enemy", "door", "room", "fog"],
        "sfx": ["creak", "whisper", "heartbeat", "scary sting", "ambient"],
        "music": ["dark", "scary", "atmospheric", "tension"],
    },
}

_DEFAULT_TYPES: Dict[str, List[str]] = {
    "model": ["character", "prop"],
    "sprite": ["character", "background", "tile", "ui"],
    "sfx": ["click", "action", "impact"],
    "music": ["ambient", "menu theme"],
}


_UI_WORDS = re.compile(r"\b(toast|banner|panel|hud|button|popup|pop up|label|score|wave|title|menu|overlay|tooltip|dialog|"
                       r"notification|achievement|healthbar|health bar|progress bar|font|cursor)s?\b")


def build_asset_manifest_from_spec(
    title: str,
    genre: str,
    platform: str = "",
    entity_hints: Optional[list] = None,
    max_assets: int = 5,
) -> List[Dict[str, Any]]:
    """
    Decompose the assets a game NEEDS (from its spec) into a typed manifest.

    Returns a list of entries:
        {"entity_id": str, "type": "model"/"sprite"/"sfx"/"music",
         "keywords": [...], "format": "glb"/"png"/"mp3"/"mp3"}

    max_assets caps the total so a build pulls a focused set (one player
    ship, one enemy, one tile, one sfx, one music) instead of the whole
    genre list — bandwidth-friendly by default.
    """
    g = (genre or "shooter").lower().strip()
    mapping = _MANIFEST_TYPES.get(g, _DEFAULT_TYPES) if isinstance(_MANIFEST_TYPES.get(g), dict) else _DEFAULT_TYPES
    entries: List[Dict[str, Any]] = []

    formats = {"model": "glb", "material": "jpg", "sprite": "png", "sfx": "mp3", "music": "mp3"}
    hint_list = entity_hints if isinstance(entity_hints, list) else []

    # Typed entity hints (from the design subagent's asset prompts) take
    # priority — the user's intent is "derive the EXACT assets the game lists",
    # not "fill from genre defaults". Each hint is classified sfx/music/model.
    used = 0
    _plat = (platform or "").lower()
    _is_3d = "threejs" in _plat or g.endswith("3d")
    _is_2d_web = any(t in _plat for t in ("phaser", "javascript", "web", "html"))
    for hint in hint_list:
        if used >= max_assets:
            return entries
        name = hint if isinstance(hint, str) else str(hint.get("name", ""))
        prompt = "" if isinstance(hint, str) else str(hint.get("prompt", ""))
        ptype = _hint_asset_type(hint, "model" if _is_3d else "sprite")
        # A 2D browser engine can't use a 3D mesh as a texture.
        if ptype == "model" and any(t in (platform or "").lower() for t in ("phaser", "javascript", "web", "html")):
            ptype = "sprite"
        # A 3D engine can't place a flat sprite in its world: what a 2D design calls a sprite is a mesh (car, rock) or a surface
        # texture (track, ground) in three.js. Without this a three.js racer got PNG car sprites and drew boxes instead.
        if _is_3d and ptype == "sprite":
            nw = re.sub(r"[_\-]+", " ", name.lower())
            if re.search(r"\b(background|sky|skybox|icon|ui|hud|button|portrait|font)\b", nw):
                continue
            ptype = "material" if re.search(r"\b(tile|tileset|ground|floor|road|track|terrain|texture|surface|grass|sand)\b", nw) else "model"
        # Interface pieces (a toast, a banner, a panel) are drawn by the game's code. Searched as sprites they come back as
        # whatever shares the word: an achievement "toast" became a slice of bread with a WAVE label on it.
        if ptype == "sprite" and _UI_WORDS.search(re.sub(r"[_\-]+", " ", name.lower())):
            continue
        keywords = _audio_search_keywords(ptype, name, prompt)
        entries.append({
            "entity_id": f"hint_{name.replace(' ', '_')[:24]}",
            "type": ptype,
            "keywords": keywords,
            "format": formats.get(ptype, "glb"),
        })
        used += 1

    # Fill remaining budget from genre defaults (ordered: model > sprite > sfx
    # > music), only when the design didn't already name what it needs.
    ordered_types = ["model", "material", "sprite", "sfx", "music"]
    for asset_type in ordered_types:
        terms = mapping.get(asset_type, [])
        if not terms or (asset_type == "model" and _is_2d_web) or (asset_type == "sprite" and _is_3d):
            continue
        for i, term in enumerate(terms[:2]):  # max 2 terms per type
            if used >= max_assets:
                return entries
            entity_id = f"{asset_type}_{title.replace(' ', '_').lower()[:16]}_{term.replace(' ', '_')[:16]}_{i}"
            entries.append({
                "entity_id": entity_id,
                "type": asset_type,
                "keywords": [term],
                "format": formats.get(asset_type, "png"),
            })
            used += 1

    return entries


_SFX_MARKERS = ("sfx", "sound", "effect", "sfx_", "hit", "boom", "laser sound",
                "shoot", "explosion", "footstep", "jump", "coin", "click")
_MUSIC_MARKERS = ("music", "bgm", "theme", "ambient", "menu", "combat music",
                  "soundtrack", "ost", "track")
_MODEL_MARKERS = ("model", "3d", "mesh", "ship", "weapon", "character", "enemy",
                  "vehicle", "prop", "rigged", "glb")


def _hint_asset_type(hint, default: str = "sprite") -> str:
    """Classify a design asset-prompt entry into model/sprite/sfx/music.

    Word-boundary matching (regex \\b) — substring matching has a real bug:
    marker "ost" matched the word "h**ost**ile", so a hostile-enemy prompt was
    misclassified as music and routed to the audio tier instead of Kenney 3D.
    `\b` keeps "ost" only as a standalone word (soundtrack/OST/etc.).
    """
    import re as _re
    if isinstance(hint, dict):
        name = (hint.get("name") or "").lower()
        prompt = (hint.get("prompt") or "").lower()
    else:
        name = str(hint).lower()
        prompt = ""
    # The hint NAME states what the asset is ("player_sprite", "coin_sfx",
    # "menu_music"); the prompt only describes it, and descriptions of
    # visuals mention actions ("1 jump pose", "spinning gold coin") that are
    # also SFX markers. Classifying on the prompt first turned player_sprite
    # and coin_collectible into sound effects (project 4d48e4b7).
    name_words = _re.sub(r"[_\-]+", " ", name)
    if default == "model" and _re.search(r"\b(floor|wall|ground|surface|material|texture|pavement|concrete|metal plate)\b", name_words):
        return "material"
    if _re.search(r"\b(sprite|tile|tileset|background|icon|texture|image|collectible|hazard|platform|portrait|sheet)\b", name_words):
        return "sprite"
    if _re.search(r"\b(sfx|sound|audio)\b", name_words):
        return "sfx"
    if _re.search(r"\b(music|bgm|theme|soundtrack|ost)\b", name_words):
        return "music"
    if _re.search(r"\b(pixel art|\d+x\d+|frame|animation|spritesheet|sprite)\b", prompt):
        return "sprite"
    blob = f"{name} {prompt}"
    for m in _SFX_MARKERS:
        if _re.search(rf"\b{_re.escape(m)}\b", blob):
            return "sfx"
    for m in _MUSIC_MARKERS:
        if _re.search(rf"\b{_re.escape(m)}\b", blob):
            return "music"
    for m in _MODEL_MARKERS:
        if _re.search(rf"\b{_re.escape(m)}\b", blob):
            return "model"
    return default


_AUDIO_KW_MAP = {
    # hint-name/partial -> OGA/Kenney-searchable terms. Keeps raw design names
    # (laser_sfx, bgm, menu_theme) out of the search — those return zero hits and
    # waste a fetch on every build.
    "bgm": "space ambient music",
    "music_theme": "game music loop",
    "menu_theme": "menu music game",
    "combat_theme": "battle music epic",
    "level_theme": "level music game",
    "boss_theme": "boss battle music",
    "title_music": "title screen music",
    "science_fiction_music": "sci-fi music space",
}


def _audio_search_keywords(ptype: str, name: str, prompt: str) -> List[str]:
    """Build router-searchable keywords for an audio hint.

    SFX: use the prompt text (e.g. "laser fire sound") — OGA/Kenney match those
    (shoot/explosion/jump/coin/select). Music: strip generic "music/bgm" words
    and use the descriptive core ("space ambient", "menu theme") so the search
    engine (which indexes content titles/tags) actually returns a track.
    """
    name_l = name.lower()
    if ptype == "material":
        # Surface searches work on short material words ("metal floor"), not sentences.
        stop = {"a", "an", "the", "of", "with", "and", "for", "dark", "light", "neon", "arena", "game", "style", "texture"}
        words = [w for w in re.sub(r"[^a-z ]+", " ", f"{name_l.replace('_', ' ')} {prompt.lower()}").split() if w not in stop and len(w) > 2]
        uniq = list(dict.fromkeys(words))
        return [" ".join(uniq[:2])] + uniq[:4] if uniq else [name_l.replace("_", " ")]
    if ptype == "music":
        if name_l in _AUDIO_KW_MAP:
            return [_AUDIO_KW_MAP[name_l]]
        core = prompt.lower() if prompt else name_l
        # drop generic noise words that return zero hits
        for w in ("music", "bgm", "ost", "soundtrack", "theme", "ambience"):
            core = core.replace(w, "").strip()
        core = " ".join(core.split())
        kw = core or _AUDIO_KW_MAP.get("bgm", "game music")
        return [kw[:64]]
    if ptype == "sprite":
        # Split underscore-names into words so word-boundary matching works:
        # "laser_bolt" -> "laser bolt" so the index term "laser" hits and routes
        # to desert-shooter-pack. Style prompts ("in space", "neon") are NOT
        # searchable objects; the name is the object.
        words = re.sub(r"[_\-]+", " ", name_l).strip()
        if not words:
            return ["icon", name_l[:48]]
        candidates = [words[:48], name_l[:48]]
        # Multi-candidate fallbacks: "laser_bolt" -> ["laser bolt", "bolt",
        # "laser"] so OGA search for "bolt" (real Bolt.png) succeeds even when
        # the full "laser bolt" search returns nothing.
        parts = [p for p in words.split() if p not in ("laser", "bolt")]
        for p in reversed(words.split()[1:]) or [words.split()[0]]:
            if p and p not in candidates:
                candidates.append(p[:48])
        return candidates[:4]
    if ptype == "model":
        # CRITICAL: for meshes the prompt phrase ("player spaceship model") is
        # what searchable gateways (Kenney 3D index, itch selection) can match —
        # the bare hint name ("hero_ship") has no overlap with any index term,
        # and route_asset skips OGA/itch for models, so a miss is a permanent
        # fallback. If the prompt looks like a descriptive spec, use the phrase,
        # but strip trailing "model"/"3d"-only noise when a real term follows
        # e.g. "character model for enemy" -> "character enemy".
        if prompt:
            phrase = " ".join(prompt.split())[:80]
            if any(w in phrase for w in _MODEL_MARKERS):
                return [f"{name_l} {phrase}".strip()]
        return [name_l[:48]]
    if ptype == "sfx":
        if prompt and name_l != prompt.lower():
            return [prompt[:64]]
        words = re.sub(r"[_\-]+", " ", name_l).strip()
        if name_l in ("hit", "jump", "coin", "shoot", "explosion", "select"):
            return [name_l]
        if words and words != name_l:
            # "laser_sfx" -> "laser sfx" so Kenney audio index "laser" hits
            return [words[:48], name_l[:48]]
        return [name_l[:48]]
    return [name[:48]]


def fetch_all_spec_assets(spec: Dict[str, Any]) -> Dict[str, Any]:
    """
    Route every entry in the spec manifest through the live router.
    Used by the builder's asset_manifest unit to REAL-DOWNLOAD the game's
    needed assets (ships, weapons, enemies, music) instead of guessing.
    """
    title = spec.get("title", "game")
    genre = spec.get("genre", "shooter")
    platform = spec.get("platform", "")
    entity_hints = spec.get("entity_hints") or []
    max_assets = int(spec.get("max_assets") or 5)

    # Curated genre kit first (e.g. platformer -> Kenney New Platformer Pack):
    # deterministic role->file mapping instead of the fuzzy keyword search.
    # Only hints the kit can't place go through the router below.
    kit_sourced: List[Dict[str, Any]] = []
    kit_manifest: List[Dict[str, Any]] = []
    try:
        from .curated_kits import fetch_kit_assets
        from .kenney_fetcher import DOWNLOAD_DIR
        kit = fetch_kit_assets(genre, platform, entity_hints, Path(DOWNLOAD_DIR) / "_kits" / (title or "game").replace("/", "_")[:40],
                               brief=f"{title} {spec.get('one_liner') or ''} {spec.get('description') or ''}")
    except Exception as e:
        print(f"[asset_router] curated kit skipped: {e}")
        kit = None
    if kit:
        kit_sourced, kit_manifest = kit["sourced"], kit["manifest"]
        entity_hints = kit["unplaced_hints"]
        # The kit already covers the genre's essentials; don't pad with
        # genre-default router searches.
        max_assets = len(entity_hints)

    manifest_entries = build_asset_manifest_from_spec(
        title, genre, platform, entity_hints, max_assets=max_assets
    )

    sourced = list(kit_sourced)
    fallbacks = []
    # Each entry is an independent chain of blocking HTTP searches/downloads
    # (Kenney -> OGA -> itch, 15-30s timeouts each); routing them one after
    # another made asset_manifest take many minutes. Route them concurrently.
    # Order of results is preserved.
    def _route(entry):
        # Determine the asset_type string route_asset expects
        # ("model"/"sprite"/"sfx"/"music"). Audio (sfx/music) now routes through
        # the router: Kenney packs ship CC0 OGGs, OGA has sound libraries.
        try:
            return route_asset(entry["entity_id"], entry["keywords"], entry["type"])
        except Exception as e:
            print(f"[asset_router] {entry['entity_id']}: route failed: {e}")
            return None

    global _GENRE_HINT
    _GENRE_HINT = str(genre or "")
    get_current_manifest()  # create the shared manifest before worker threads
    from concurrent.futures import ThreadPoolExecutor
    workers = max(1, min(len(manifest_entries), int(os.getenv("PROSPER_ASSET_FETCH_WORKERS", "4"))))
    with ThreadPoolExecutor(max_workers=workers) as pool:
        routed = list(pool.map(_route, manifest_entries)) if manifest_entries else []

    for entry, result in zip(manifest_entries, routed):
        atype = entry["type"]
        if result is not None:
            sourced.append({
                "entity_id": entry["entity_id"],
                "type": atype,
                "local_path": result.get("local_path"),
                **{f"meta_{k}": v for k, v in (result.get("metadata") or {}).items()},
            })
        else:
            fallbacks.append(entry["entity_id"])

    return {
        "manifest": kit_manifest + manifest_entries,
        "sourced": sourced,
        "fallbacks": fallbacks,
        "sourced_count": len(sourced),
        "fallback_count": len(fallbacks),
    }


def reset_manifest():
    """Reset the manifest for a new build"""
    global _current_manifest
    _current_manifest = None


def generate_credits_file():
    """Generate ASSET_CREDITS.md from the current manifest"""
    manifest = get_current_manifest()
    credits = AssetCredits(str(manifest.credits_path))

    for result in manifest.results:
        credits.add_result(result)

    credits.generate_credits_file()
    manifest.credits_path = credits.output_path

    return manifest.credits_path


def get_telemetry() -> dict:
    """Get telemetry about asset sourcing"""
    manifest = get_current_manifest()

    tier_counts = {
        "tier_1_kenney": 0,
        "tier_2_oga": 0,
        "tier_3_itch": 0
    }

    for result in manifest.results:
        if result.tier_used == 1:
            tier_counts["tier_1_kenney"] += 1
        elif result.tier_used == 2:
            tier_counts["tier_2_oga"] += 1
        elif result.tier_used == 3:
            tier_counts["tier_3_itch"] += 1

    return {
        "total_sourced": len(manifest.results),
        "generation_fallbacks": len(manifest.generation_fallbacks),
        "placeholder_fallbacks": len(manifest.placeholder_fallbacks),
        **tier_counts
    }
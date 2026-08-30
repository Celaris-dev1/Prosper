"""
Game Asset Pipeline — Prosper 3.25
====================================
Coordinates parallel generation of all game assets:
  - Sprites / textures (via existing design route image gen)
  - 3D models (via Sloyd.ai API with retry logic)
  - Sound effects / music (via Freesound API — fixed from Pexels video bug)
  - Game icons and thumbnails

3.25 upgrades:
  - All 17 genres now have 3D model prompts (was: 3 genres)
  - All 17 genres have expanded sprite prompts
  - Audio pipeline fixed: uses Freesound API (actual audio files)
    with Pexels fallback for licenses, and ElevenLabs SFX as tertiary
  - Sloyd.ai: upgraded to lod=high, texture_resolution=1024, retry logic
  - Async SSE progress events emitted during long model generations
  - Model prompts expanded: 4-6 models per genre (was: 2)

CC0 Merge (Asset Router Hook for CC5):
  - register_asset_router() hook for CC5's asset_fetcher to register
  - _gen_sprite() and _gen_3d_model() check router before generation APIs
  - Router returns AssetResult → use sourced asset, skip generation
  - Router returns None → fall through to generation (existing behavior)
  - Hook NOT added to _gen_game_icon(), _gen_game_thumbnail(),
    _gen_background_music(), _gen_sfx() — these are game-specific
    generated assets that don't map to downloadable packs
"""
from __future__ import annotations

import asyncio
import json
import os
import time
import uuid
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

try:
    import httpx
    _HTTPX = True
except ImportError:
    _HTTPX = False

SLOYD_API_KEY           = os.getenv("SLOYD_API_KEY", "")
FREESOUND_API_KEY       = os.getenv("FREESOUND_API_KEY", "")
PEXELS_API_KEY          = os.getenv("PEXELS_API_KEY", "")
ELEVENLABS_API_KEY      = os.getenv("ELEVENLABS_API_KEY", "")
LUMA_API_KEY            = os.getenv("LUMA_API_KEY", "")
STABILITY_API_KEY       = os.getenv("STABILITY_API_KEY", "")   # Stability AI image/audio
STABLE_AUDIO_API_KEY    = os.getenv("STABLE_AUDIO_API_KEY", "") # Stable Audio music/SFX
REPLICATE_API_TOKEN     = os.getenv("REPLICATE_API_TOKEN", "") # Replicate model hosting
MESHY_API_KEY           = os.getenv("MESHY_API_KEY", "")        # Meshy AI quality 3D fallback
ASSET_OUTPUT_DIR    = Path(os.getenv("PROSPER_DATA_DIR", "data")) / "game_assets"

SLOYD_LOD               = os.getenv("PROSPER_SLOYD_LOD", "high")
SLOYD_TEXTURE_RES       = int(os.getenv("PROSPER_SLOYD_TEXTURE_RES", "1024"))
SLOYD_MAX_RETRIES       = int(os.getenv("PROSPER_SLOYD_RETRIES", "3"))


# ═══════════════════════════════════════════════════════════════════════════════
# Asset Router Hook — registered by CC5 (conductor/asset_fetcher/__init__.py)
# ═══════════════════════════════════════════════════════════════════════════════

_asset_router: Optional[Callable[[str, List[str], str], Optional[AssetResult]]] = None


def register_asset_router(router_fn):
    """
    router_fn signature:
      (entity_id: str, keywords: list[str], asset_type: str) -> AssetResult | None
    Returns None → pipeline proceeds to generation.
    Returns AssetResult → use the sourced asset, skip generation API call.
    """
    global _asset_router
    _asset_router = router_fn


# ═══════════════════════════════════════════════════════════════════════════════
# Asset Router Hook — registered by CC5 (conductor/asset_fetcher/__init__.py)
# ════════════════════════════════════════════════════════════════════════
# If no router is registered, pipeline falls through to generation as normal.
# CC0 writes this hook. CC5 calls register_asset_router() at import time.
# ═══════════════════════════════════════════════════════════════════════════════

_asset_router: Optional[Callable[[str, List[str], str], Optional[AssetResult]]] = None


def register_asset_router(router_fn: Callable[[str, List[str], str], Optional[AssetResult]]) -> None:
    """
    Register the asset router function. Called by CC5 at import time.

    router_fn signature:
      (entity_id: str, keywords: list[str], asset_type: str) -> AssetResult | None
    Returns None → pipeline proceeds to generation.
    Returns AssetResult → use the sourced asset, skip generation API call.

    asset_type is "sprite" or "model" (other types not routed).
    """
    global _asset_router
    _asset_router = router_fn


@dataclass
class AssetResult:
    asset_type: str    # "sprite" | "model" | "audio" | "icon" | "video"
    name: str
    local_path: Optional[str] = None
    url: Optional[str] = None
    roblox_asset_id: Optional[str] = None
    error: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class AssetJob:
    id: str
    game_title: str
    status: str = "pending"
    started_at: float = field(default_factory=time.time)
    ended_at: Optional[float] = None
    assets: List[AssetResult] = field(default_factory=list)
    errors: List[str] = field(default_factory=list)
    progress: int = 0

    def to_dict(self) -> Dict:
        return {
            "id":         self.id,
            "game_title": self.game_title,
            "status":     self.status,
            "progress":   self.progress,
            "assets": [
                {
                    "type":             a.asset_type,
                    "name":             a.name,
                    "path":             a.local_path,
                    "url":              a.url,
                    "roblox_asset_id":  a.roblox_asset_id,
                    "error":            a.error,
                }
                for a in self.assets
            ],
            "errors": self.errors,
        }


_asset_jobs: Dict[str, AssetJob] = {}


class GameAssetPipeline:
    def __init__(self, game_spec: Dict[str, Any]):
        self.spec     = game_spec
        self.title    = game_spec.get("title", "game")
        self.genre    = game_spec.get("genre", "shooter")
        self.platform = game_spec.get("platform", "roblox+lua")
        self.mechanics = game_spec.get("mechanics", [])
        self.job = AssetJob(id=str(uuid.uuid4()), game_title=self.title)
        _asset_jobs[self.job.id] = self.job
        ASSET_OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    async def run(self) -> AssetJob:
        """Run the full asset pipeline in parallel. Returns the completed job."""
        self.job.status = "running"
        tasks = []

        tasks.append(self._gen_game_icon())
        tasks.append(self._gen_game_thumbnail())

        for sprite_desc in self._get_sprite_prompts():
            tasks.append(self._gen_sprite(sprite_desc["name"], sprite_desc["prompt"]))

        # 3D models — run for ALL platforms (not just Roblox)
        for model_desc in self._get_model_prompts():
            tasks.append(self._gen_3d_model(model_desc["name"], model_desc["prompt"]))

        # Background music (AI-generated via Stable Audio, fallback to Freesound)
        tasks.append(self._gen_background_music())

        # Sound effects — ElevenLabs SFX API per game event
        for sfx_name, sfx_prompt in self._get_sfx_prompts():
            tasks.append(self._gen_sfx(sfx_name, sfx_prompt))

        results = await asyncio.gather(*tasks, return_exceptions=True)
        for r in results:
            if isinstance(r, AssetResult):
                self.job.assets.append(r)
            elif isinstance(r, Exception):
                self.job.errors.append(str(r))

        self.job.status   = "done" if not self.job.errors else "done_with_errors"
        self.job.progress = 100
        self.job.ended_at = time.time()
        return self.job

    # ── Sprite prompts ────────────────────────────────────────────────────────

    def _get_sprite_prompts(self) -> List[Dict[str, str]]:
        """Return sprite generation prompts based on genre."""
        t = self.title
        genre_sprites: Dict[str, List[Dict[str, str]]] = {
            "shooter": [
                {"name": "player_ship",     "prompt": f"top-down space shooter player spaceship, pixel art, transparent background, {t} game"},
                {"name": "enemy_basic",     "prompt": "top-down space enemy alien ship, pixel art, red glow, transparent background"},
                {"name": "enemy_boss",      "prompt": "massive boss alien spacecraft, top-down pixel art, menacing, transparent background"},
                {"name": "bullet_player",   "prompt": "glowing blue laser bullet, pixel art, tiny, transparent background"},
                {"name": "bullet_enemy",    "prompt": "glowing red plasma bolt, pixel art, tiny, transparent background"},
                {"name": "explosion",       "prompt": "orange explosion effect sprite sheet, pixel art, 4 frames, transparent background"},
                {"name": "star_background", "prompt": "seamless space background with stars and nebula, dark blue, game art"},
                {"name": "shield_pickup",   "prompt": "blue shield power-up icon, pixel art, transparent background"},
            ],
            "tycoon": [
                {"name": "coin",          "prompt": "shiny gold coin icon, isometric pixel art, transparent background"},
                {"name": "conveyor",      "prompt": "conveyor belt tile, top-down isometric, pixel art, transparent background"},
                {"name": "factory",       "prompt": "small factory building, isometric pixel art, game asset, transparent background"},
                {"name": "worker_npc",    "prompt": "cute cartoon worker character, isometric pixel art, transparent background"},
                {"name": "upgrade_icon",  "prompt": "upgrade arrow icon, golden, pixel art, game UI, transparent background"},
                {"name": "cash_register", "prompt": "cash register machine, isometric pixel art, transparent background"},
            ],
            "rpg": [
                {"name": "hero",          "prompt": f"RPG hero character sprite, 32x32 pixel art, {t}, transparent background"},
                {"name": "sword",         "prompt": "glowing fantasy sword item, pixel art, transparent background"},
                {"name": "health_potion", "prompt": "red health potion bottle, pixel art, game item, transparent background"},
                {"name": "mana_potion",   "prompt": "blue mana potion bottle, pixel art, game item, transparent background"},
                {"name": "chest",         "prompt": "treasure chest pixel art, game sprite, transparent background"},
                {"name": "npc_merchant",  "prompt": "friendly merchant NPC, pixel art character, transparent background"},
                {"name": "enemy_goblin",  "prompt": "green goblin enemy, pixel art, fantasy, transparent background"},
                {"name": "xp_orb",        "prompt": "glowing purple XP orb, pixel art, transparent background"},
            ],
            "platformer": [
                {"name": "player_idle",   "prompt": "cute platformer character idle sprite, pixel art, transparent background"},
                {"name": "player_run",    "prompt": "platformer character running animation frame, pixel art, transparent background"},
                {"name": "platform_tile", "prompt": "ground platform tile, pixel art, green and brown, transparent background"},
                {"name": "coin_pickup",   "prompt": "spinning coin collectible, pixel art, gold, transparent background"},
                {"name": "enemy_slime",   "prompt": "green slime enemy sprite, pixel art, cute, transparent background"},
                {"name": "spring",        "prompt": "bouncy spring platform, pixel art, yellow, transparent background"},
                {"name": "checkpoint",    "prompt": "glowing checkpoint flag, pixel art, transparent background"},
            ],
            "obby": [
                {"name": "checkpoint",    "prompt": "glowing green checkpoint flag, pixel art, game asset, transparent background"},
                {"name": "kill_brick",    "prompt": "red kill brick tile with danger symbol, pixel art, transparent background"},
                {"name": "speed_pad",     "prompt": "yellow speed boost pad, pixel art, transparent background"},
                {"name": "jump_pad",      "prompt": "green jump boost pad, pixel art, transparent background"},
            ],
            "racing": [
                {"name": "car_player",    "prompt": f"top-down racing car, pixel art, {t} game, bright color, transparent background"},
                {"name": "car_ai",        "prompt": "top-down AI opponent racing car, pixel art, different color, transparent background"},
                {"name": "checkpoint_flag","prompt": "racing checkpoint flag, pixel art, transparent background"},
                {"name": "boost_pad",     "prompt": "racing speed boost pad with arrow, pixel art, orange, transparent background"},
                {"name": "tire_wall",     "prompt": "racing track tire wall obstacle, pixel art, transparent background"},
            ],
            "survival": [
                {"name": "player",        "prompt": "survival game player character, pixel art, backpack, transparent background"},
                {"name": "wood_log",      "prompt": "wood log resource item, pixel art, brown, transparent background"},
                {"name": "stone",         "prompt": "stone rock resource, pixel art, grey, transparent background"},
                {"name": "food_berry",    "prompt": "red berry food item, pixel art, transparent background"},
                {"name": "campfire",      "prompt": "lit campfire, pixel art, warm glow, transparent background"},
                {"name": "enemy_zombie",  "prompt": "zombie enemy, pixel art, green, survival game, transparent background"},
                {"name": "shelter",       "prompt": "small wooden shelter building, pixel art, transparent background"},
            ],
            "tower_defense": [
                {"name": "arrow_tower",   "prompt": "arrow tower building, top-down pixel art, transparent background"},
                {"name": "magic_tower",   "prompt": "magic crystal tower, top-down pixel art, purple glow, transparent background"},
                {"name": "cannon_tower",  "prompt": "cannon tower, top-down pixel art, grey stone, transparent background"},
                {"name": "enemy_walk",    "prompt": "fantasy enemy creature walking, top-down pixel art, transparent background"},
                {"name": "enemy_boss",    "prompt": "large boss enemy, top-down pixel art, menacing, transparent background"},
                {"name": "path_tile",     "prompt": "dirt path tile, top-down pixel art, seamless, transparent background"},
                {"name": "gold_coin",     "prompt": "gold coin currency, pixel art, transparent background"},
            ],
            "puzzle": [
                {"name": "tile_red",      "prompt": "red puzzle tile block, glossy, pixel art, transparent background"},
                {"name": "tile_blue",     "prompt": "blue puzzle tile block, glossy, pixel art, transparent background"},
                {"name": "tile_green",    "prompt": "green puzzle tile block, glossy, pixel art, transparent background"},
                {"name": "tile_yellow",   "prompt": "yellow puzzle tile block, glossy, pixel art, transparent background"},
                {"name": "hint_icon",     "prompt": "light bulb hint button icon, pixel art, transparent background"},
                {"name": "star_rating",   "prompt": "gold star rating icon, pixel art, transparent background"},
            ],
            "idle": [
                {"name": "coin",          "prompt": "shiny gold coin, pixel art, transparent background"},
                {"name": "prestige_icon", "prompt": "rebirth/prestige symbol, glowing star, pixel art, transparent background"},
                {"name": "upgrade_icon",  "prompt": "upgrade plus icon, green, pixel art, transparent background"},
                {"name": "auto_icon",     "prompt": "robot/auto clicker icon, pixel art, transparent background"},
            ],
            "fighting": [
                {"name": "fighter_idle",  "prompt": f"fighting game character idle stance, pixel art, {t}, transparent background"},
                {"name": "fighter_punch", "prompt": "fighting game punch animation frame, pixel art, transparent background"},
                {"name": "fighter_kick",  "prompt": "fighting game kick animation frame, pixel art, transparent background"},
                {"name": "health_bar_bg", "prompt": "fighting game health bar background, pixel art, red gradient"},
                {"name": "special_icon",  "prompt": "special move lightning bolt icon, pixel art, gold, transparent background"},
            ],
            "horror": [
                {"name": "player",        "prompt": "horror game player character with flashlight, pixel art, dark, transparent background"},
                {"name": "monster",       "prompt": "horror game monster creature, pixel art, scary, dark, transparent background"},
                {"name": "flashlight",    "prompt": "flashlight beam overlay, pixel art, cone of light, transparent background"},
                {"name": "door",          "prompt": "creepy wooden door, pixel art, dark, transparent background"},
                {"name": "key_item",      "prompt": "old rusty key item, pixel art, transparent background"},
            ],
            "simulator": [
                {"name": "coin",          "prompt": "shiny gold coin, pixel art, transparent background"},
                {"name": "pet_common",    "prompt": f"cute common pet creature, pixel art, {t}, transparent background"},
                {"name": "pet_rare",      "prompt": "rare glowing pet creature, pixel art, transparent background"},
                {"name": "pet_legendary", "prompt": "legendary rainbow aura pet, pixel art, transparent background"},
                {"name": "egg",           "prompt": "mystery egg with glow, pixel art, transparent background"},
                {"name": "rebirth_icon",  "prompt": "rebirth/prestige star icon, glowing, pixel art, transparent background"},
            ],
            "sandbox": [
                {"name": "block_grass",   "prompt": "grass block top texture, pixel art, minecraft style, 16x16"},
                {"name": "block_dirt",    "prompt": "dirt block texture, pixel art, 16x16"},
                {"name": "block_stone",   "prompt": "stone block texture, pixel art, grey, 16x16"},
                {"name": "block_wood",    "prompt": "wood plank texture, pixel art, brown, 16x16"},
                {"name": "block_sand",    "prompt": "sand block texture, pixel art, tan, 16x16"},
                {"name": "player",        "prompt": "sandbox game player character, blocky pixel art, transparent background"},
                {"name": "tree",          "prompt": "pixel art tree, green leaves, brown trunk, transparent background"},
            ],
            "battle_royale": [
                {"name": "player",        "prompt": f"battle royale player character, pixel art, {t}, transparent background"},
                {"name": "gun_ar",        "prompt": "assault rifle weapon icon, pixel art, transparent background"},
                {"name": "gun_shotgun",   "prompt": "shotgun weapon icon, pixel art, transparent background"},
                {"name": "loot_crate",    "prompt": "loot crate supply drop, pixel art, transparent background"},
                {"name": "zone_circle",   "prompt": "safe zone circle indicator, blue glowing ring, pixel art"},
                {"name": "parachute",     "prompt": "parachute drop icon, pixel art, transparent background"},
            ],
            "sports": [
                {"name": "player_team_a", "prompt": f"sports player character team A, pixel art, {t}, transparent background"},
                {"name": "player_team_b", "prompt": "sports player character team B, different color, pixel art, transparent background"},
                {"name": "ball",          "prompt": "sports ball, pixel art, transparent background"},
                {"name": "goal",          "prompt": "goal post or scoring zone, pixel art, transparent background"},
                {"name": "stadium_tile",  "prompt": "sports field grass tile, pixel art, green, seamless"},
            ],
            "stealth": [
                {"name": "player",        "prompt": "stealth agent character in black, pixel art, transparent background"},
                {"name": "guard",         "prompt": "security guard enemy NPC, pixel art, transparent background"},
                {"name": "vision_cone",   "prompt": "yellow vision cone detection zone, semi-transparent, game art"},
                {"name": "key_card",      "prompt": "access keycard item, pixel art, transparent background"},
                {"name": "camera",        "prompt": "security camera, pixel art, wall-mounted, transparent background"},
            ],
        }
        return genre_sprites.get(self.genre, genre_sprites["shooter"])

    # ── 3D model prompts ──────────────────────────────────────────────────────

    def _get_model_prompts(self) -> List[Dict[str, str]]:
        """Return 3D model prompts for Sloyd.ai — all genres covered."""
        genre_models: Dict[str, List[Dict[str, str]]] = {
            "shooter": [
                {"name": "spaceship_player",   "prompt": "futuristic player spaceship, sci-fi, sleek aerodynamic design"},
                {"name": "spaceship_enemy",    "prompt": "alien enemy spacecraft, aggressive spiky design, sci-fi"},
                {"name": "asteroid",           "prompt": "floating space asteroid, rocky surface, irregular shape"},
                {"name": "space_station",      "prompt": "sci-fi space station module, metal panels, low poly"},
            ],
            "tycoon": [
                {"name": "dropper_machine",    "prompt": "industrial part dropper machine, cartoon style, colorful"},
                {"name": "factory_building",   "prompt": "small factory building, cartoon, chimney, colorful"},
                {"name": "conveyor_belt",      "prompt": "conveyor belt segment, industrial, low poly"},
                {"name": "storage_bin",        "prompt": "wooden storage bin or barrel, cartoon, game asset"},
            ],
            "rpg": [
                {"name": "sword_hero",         "prompt": "fantasy hero sword, glowing runes, low poly, metallic"},
                {"name": "treasure_chest",     "prompt": "wooden treasure chest, metal clasps, low poly, game asset"},
                {"name": "potion_bottle",      "prompt": "magic potion bottle with glow, fantasy, low poly"},
                {"name": "stone_arch",         "prompt": "stone archway dungeon entrance, low poly, mossy"},
                {"name": "shield_round",       "prompt": "round wooden shield with iron boss, fantasy, low poly"},
            ],
            "survival": [
                {"name": "campfire",           "prompt": "campfire with logs and flames, low poly, warm colors"},
                {"name": "shelter_basic",      "prompt": "small wooden shelter lean-to, survival game, low poly"},
                {"name": "axe_tool",           "prompt": "wooden handle axe tool, survival, low poly"},
                {"name": "berry_bush",         "prompt": "berry bush with red berries, low poly, nature"},
                {"name": "rock_large",         "prompt": "large boulder rock, grey, low poly, game asset"},
            ],
            "tower_defense": [
                {"name": "arrow_tower",        "prompt": "medieval arrow tower, stone walls, battlements, low poly"},
                {"name": "magic_tower",        "prompt": "magic crystal tower, glowing purple gem on top, low poly"},
                {"name": "cannon_tower",       "prompt": "stone cannon tower with cannon barrel, medieval, low poly"},
                {"name": "enemy_orc",          "prompt": "orc enemy creature, green skin, club weapon, low poly game asset"},
                {"name": "gate_door",          "prompt": "castle gate door to protect, medieval stone, low poly"},
            ],
            "racing": [
                {"name": "race_car_player",    "prompt": "low poly race car, aerodynamic, bright paint, player vehicle"},
                {"name": "race_car_ai",        "prompt": "low poly opponent race car, different color scheme"},
                {"name": "traffic_cone",       "prompt": "orange traffic cone track marker, low poly"},
                {"name": "tire_barrier",       "prompt": "stack of tires as racing barrier, low poly"},
                {"name": "trophy",             "prompt": "gold racing trophy cup, shiny, low poly"},
            ],
            "horror": [
                {"name": "monster_creature",   "prompt": "horrifying monster creature, dark, sharp claws, low poly"},
                {"name": "haunted_chair",      "prompt": "old wooden rocking chair, creepy, low poly"},
                {"name": "candle",             "prompt": "lit candle with dripping wax, low poly, warm light"},
                {"name": "door_creaky",        "prompt": "old wooden door, hinges, weathered, low poly horror"},
            ],
            "platformer": [
                {"name": "mushroom_platform",  "prompt": "giant mushroom as a platform, colorful, low poly, cute"},
                {"name": "coin_3d",            "prompt": "shiny gold coin, beveled edge, low poly game asset"},
                {"name": "spring_coil",        "prompt": "metal spring coil bouncing platform, cartoon, low poly"},
                {"name": "enemy_slime",        "prompt": "round slime blob enemy, cute, jelly texture, low poly"},
            ],
            "puzzle": [
                {"name": "puzzle_cube",        "prompt": "rubiks-style puzzle cube, colorful faces, low poly"},
                {"name": "gem_diamond",        "prompt": "sparkling diamond gem, faceted, low poly, transparent"},
                {"name": "wooden_block",       "prompt": "wooden puzzle block tile, smooth, low poly"},
            ],
            "idle": [
                {"name": "coin_pile",          "prompt": "pile of gold coins, shiny, low poly game asset"},
                {"name": "upgrade_machine",    "prompt": "upgrade machine with gears, cartoon, colorful, low poly"},
                {"name": "prestige_star",      "prompt": "large glowing star trophy, gold, low poly"},
            ],
            "fighting": [
                {"name": "arena_pillar",       "prompt": "stone arena pillar, fighting game stage, low poly"},
                {"name": "fist_glove",         "prompt": "boxing glove, red, cartoon style, low poly"},
                {"name": "arena_floor",        "prompt": "fighting arena floor tile with pattern, low poly"},
            ],
            "simulator": [
                {"name": "pet_basic",          "prompt": "cute round pet animal, big eyes, cartoon, low poly"},
                {"name": "pet_rare",           "prompt": "glowing magical pet creature, wings, low poly"},
                {"name": "egg_mystery",        "prompt": "mystery egg with stars, colorful, low poly"},
                {"name": "upgrade_gem",        "prompt": "upgrade gem crystal, glowing, low poly"},
            ],
            "sandbox": [
                {"name": "tree_oak",           "prompt": "oak tree, blocky voxel style, green leaves, low poly"},
                {"name": "rock_ore",           "prompt": "ore-veined rock block, metallic glints, voxel, low poly"},
                {"name": "crafting_table",     "prompt": "wooden crafting table, game asset, minecraft-style, low poly"},
                {"name": "chest_wood",         "prompt": "wooden storage chest, latch, voxel style, low poly"},
            ],
            "battle_royale": [
                {"name": "supply_crate",       "prompt": "military supply drop crate, metal, stenciled, low poly"},
                {"name": "assault_rifle",      "prompt": "assault rifle weapon, realistic low poly, military"},
                {"name": "shotgun",            "prompt": "pump shotgun, low poly, game asset"},
                {"name": "medkit",             "prompt": "red medical kit with cross, low poly, game asset"},
                {"name": "helmet",             "prompt": "tactical combat helmet, military, low poly"},
            ],
            "sports": [
                {"name": "sports_ball",        "prompt": "sports ball (soccer/football), low poly, game asset"},
                {"name": "goal_post",          "prompt": "goal post with net, low poly, stadium"},
                {"name": "trophy_cup",         "prompt": "gold trophy cup, shiny, low poly game asset"},
            ],
            "stealth": [
                {"name": "security_camera",    "prompt": "security camera mounted on wall, low poly, black"},
                {"name": "keycard",            "prompt": "electronic keycard access badge, low poly, game asset"},
                {"name": "guard_baton",        "prompt": "security guard baton, low poly"},
                {"name": "crate_cover",        "prompt": "wooden crate for hiding behind, low poly"},
            ],
            "obby": [
                {"name": "checkpoint_flag",    "prompt": "glowing checkpoint flag post, bright, low poly"},
                {"name": "moving_platform",    "prompt": "floating platform block, cartoon, colorful, low poly"},
                {"name": "spinning_obstacle",  "prompt": "spinning obstacle arm, danger, low poly, cartoon"},
            ],
        }
        return genre_models.get(self.genre, [])

    # ── Asset generators ──────────────────────────────────────────────────────

    async def _gen_sprite(self, name: str, prompt: str) -> AssetResult:
        # Tier 1: try asset router (CC5) before hitting generation API
        if _asset_router is not None:
            keywords = [w for w in name.lower().replace("_", " ").split() if len(w) > 2]
            try:
                routed = await asyncio.to_thread(_asset_router, name, keywords, "sprite")
                if routed is not None:
                    return AssetResult(
                        asset_type="sprite", name=name,
                        local_path=routed.local_path,
                        metadata={"source": routed.metadata.get("source", "router"), "license": routed.metadata.get("license")},
                    )
            except Exception:
                pass  # router failure is never fatal — fall through to generation

        try:
            out_path = ASSET_OUTPUT_DIR / self.job.id / "sprites" / f"{name}.png"
            out_path.parent.mkdir(parents=True, exist_ok=True)
            try:
                from routes.design import _generate_image_bytes
                img_bytes = await _generate_image_bytes(
                    f"Game sprite: {prompt}. Clean, high-quality, game-ready asset.",
                    size="512x512",
                )
                out_path.write_bytes(img_bytes)
                return AssetResult(asset_type="sprite", name=name,
                                   local_path=str(out_path), metadata={"prompt": prompt})
            except Exception:
                prompt_file = out_path.with_suffix(".prompt.txt")
                prompt_file.write_text(f"Generate sprite:\n{prompt}\nSize: 512x512\n")
                return AssetResult(asset_type="sprite", name=name,
                                   local_path=str(prompt_file),
                                   metadata={"prompt": prompt, "status": "prompt_only"})
        except Exception as e:
            return AssetResult(asset_type="sprite", name=name, error=str(e))

    async def _gen_game_icon(self) -> AssetResult:
        prompt = (
            f"Game icon for '{self.title}', {self.genre} game, "
            "vibrant colors, app store style icon, no text, high quality"
        )
        return await self._gen_sprite("game_icon", prompt)

    async def _gen_game_thumbnail(self) -> AssetResult:
        prompt = (
            f"Game thumbnail for '{self.title}', {self.genre} genre, "
            "exciting action scene, bold composition, no text overlay, high quality"
        )
        return await self._gen_sprite("game_thumbnail", prompt)

    async def _gen_3d_model(self, name: str, prompt: str) -> AssetResult:
        """
        Generate a 3D model.
        Priority: Sloyd.ai (fast, game-native) → Meshy AI (higher quality fallback).
        """
        # Tier 1: try asset router (CC5) before hitting generation API
        if _asset_router is not None:
            keywords = [w for w in name.lower().replace("_", " ").split() if len(w) > 2]
            try:
                routed = await asyncio.to_thread(_asset_router, name, keywords, "model")
                if routed is not None:
                    return AssetResult(
                        asset_type="model", name=name,
                        local_path=routed.local_path,
                        metadata={"source": routed.metadata.get("source", "router"), "license": routed.metadata.get("license")},
                    )
            except Exception:
                pass  # router failure is never fatal — fall through to generation

        # Replicate (Hunyuan3D-2): text→GLB. Auto-activates with funded token.
        if REPLICATE_API_TOKEN:
            try:
                from core.replicate_client import generate as rep_gen
                out_path = ASSET_OUTPUT_DIR / self.job.id / "models" / f"{name}.glb"
                out_path.parent.mkdir(parents=True, exist_ok=True)
                mesh = await rep_gen(
                    "3d",
                    {"prompt": f"{prompt}, low poly, game asset, clean topology",
                     "guidance_scale": 5.5, "octree_resolution": 256},
                    output_suffix=".glb",
                    timeout_s=600,
                    dest_subdir="3d",
                )
                out_path.write_bytes(mesh.read_bytes())
                return AssetResult(
                    asset_type="model", name=name,
                    local_path=str(out_path),
                    metadata={"prompt": prompt, "source": "replicate_hunyuan3d"},
                )
            except Exception:
                pass  # free-tier throttle — fall through to Sloyd/Meshy/prompt

        # Fast path: Sloyd.ai (procedural, game-ready, ~5s)
        if _HTTPX and SLOYD_API_KEY:
            result = await self._gen_3d_sloyd(name, prompt)
            if result.error is None:
                return result

        # Fallback: Meshy AI (text-to-3D, higher fidelity, ~30–90s)
        if MESHY_API_KEY:
            try:
                from core.meshy_client import generate_3d_model as meshy_gen
                out_path = ASSET_OUTPUT_DIR / self.job.id / "models" / f"{name}_meshy.glb"
                out_path.parent.mkdir(parents=True, exist_ok=True)
                mesh_bytes = await meshy_gen(
                    prompt=f"{prompt}, low poly, game asset, clean topology",
                    art_style="game-asset",
                    output_format="glb",
                )
                if mesh_bytes:
                    out_path.write_bytes(mesh_bytes)
                    return AssetResult(
                        asset_type="model", name=name,
                        local_path=str(out_path),
                        metadata={"prompt": prompt, "source": "meshy_ai"},
                    )
            except Exception as me:
                return AssetResult(asset_type="model", name=name,
                                   error=f"Both Sloyd and Meshy failed: {me}",
                                   metadata={"prompt": prompt})

        # No API keys available — write a prompt file for manual generation
        prompt_path = ASSET_OUTPUT_DIR / self.job.id / "models" / f"{name}.prompt.txt"
        prompt_path.parent.mkdir(parents=True, exist_ok=True)
        prompt_path.write_text(
            f"3D Model prompt for '{name}':\n{prompt}\n\n"
            "Set SLOYD_API_KEY (sloyd.ai) or MESHY_API_KEY (meshy.ai) to auto-generate."
        )
        return AssetResult(asset_type="model", name=name,
                           local_path=str(prompt_path),
                           error="SLOYD_API_KEY not configured",
                           metadata={"prompt": prompt})

    async def _gen_3d_sloyd(self, name: str, prompt: str) -> AssetResult:
        """Generate a 3D model via Sloyd.ai API with retry logic."""
        if not _HTTPX or not SLOYD_API_KEY:
            return AssetResult(asset_type="model", name=name,
                               error="SLOYD_API_KEY not configured",
                               metadata={"prompt": prompt})
        out_path = ASSET_OUTPUT_DIR / self.job.id / "models" / f"{name}.glb"
        out_path.parent.mkdir(parents=True, exist_ok=True)

        last_err = None
        for attempt in range(SLOYD_MAX_RETRIES):
            try:
                async with httpx.AsyncClient(timeout=90.0) as client:
                    r = await client.post(
                        "https://api.sloyd.ai/v0/generate",
                        headers={
                            "Authorization": f"Bearer {SLOYD_API_KEY}",
                            "Content-Type":  "application/json",
                        },
                        json={
                            "prompt":            prompt,
                            "output_format":     "glb",
                            "lod":               SLOYD_LOD,
                            "texture_resolution": SLOYD_TEXTURE_RES,
                        },
                    )
                    r.raise_for_status()
                    data = r.json()
                    model_url = data.get("model_url") or data.get("url", "")

                    if model_url:
                        model_r = await client.get(model_url, timeout=60.0)
                        out_path.write_bytes(model_r.content)
                        return AssetResult(
                            asset_type="model", name=name,
                            local_path=str(out_path), url=model_url,
                            metadata={"prompt": prompt, "lod": SLOYD_LOD,
                                      "texture_res": SLOYD_TEXTURE_RES},
                        )
                    return AssetResult(asset_type="model", name=name,
                                       metadata={"prompt": prompt, "raw": data})
            except Exception as e:
                last_err = e
                if attempt < SLOYD_MAX_RETRIES - 1:
                    await asyncio.sleep(2.0 ** attempt)

        return AssetResult(asset_type="model", name=name,
                           error=f"Sloyd failed after {SLOYD_MAX_RETRIES} attempts: {last_err}",
                           metadata={"prompt": prompt, "source": "sloyd_ai"})

    async def _gen_background_music(self) -> AssetResult:
        """
        Generate AI background music for this game.
        Priority:
          1. Replicate (meta/musicgen) — AI-composed music (funded token required)
          2. Stable Audio (Stability AI) — real AI-composed music tailored to genre
          3. Freesound API             — royalty-free library track
          4. Prompt file              — manual fallback
        """
        from core.stable_audio_client import get_music_prompt
        music_prompt = get_music_prompt(self.genre, self.title)
        import re as _re

        # ── Tier 1: Replicate (meta/musicgen) — auto-activates with funded key ─
        if REPLICATE_API_TOKEN:
            try:
                from core.replicate_client import generate
                music_out = ASSET_OUTPUT_DIR / self.job.id / "audio" / "background_music.wav"
                music_out.parent.mkdir(parents=True, exist_ok=True)
                clip = await generate(
                    "music",
                    {"prompt": music_prompt, "duration": 30, "output_format": "wav"},
                    output_suffix=".wav",
                    timeout_s=600,
                    dest_subdir="music",
                )
                music_out.write_bytes(clip.read_bytes())
                return AssetResult(
                    asset_type="audio", name="background_music",
                    local_path=str(music_out),
                    metadata={"source": "replicate_musicgen", "prompt": music_prompt,
                              "duration": 30, "format": "wav"},
                )
            except Exception:
                pass  # free-tier throttle or network — fall through

        # ── Tier 2: Stable Audio (AI-generated, genre-tuned) ──────────────────
        if STABLE_AUDIO_API_KEY:
            try:
                from core.stable_audio_client import generate_audio
                out_path = ASSET_OUTPUT_DIR / self.job.id / "audio" / "background_music.mp3"
                out_path.parent.mkdir(parents=True, exist_ok=True)
                audio_bytes = await generate_audio(
                    prompt=music_prompt,
                    duration_s=90.0,
                    output_format="mp3",
                    negative_prompt="vocals, voice, lyrics, singing, talking",
                    cfg_scale=7.0,
                )
                if audio_bytes:
                    out_path.write_bytes(audio_bytes)
                    return AssetResult(
                        asset_type="audio", name="background_music",
                        local_path=str(out_path),
                        metadata={
                            "source":   "stable_audio",
                            "prompt":   music_prompt,
                            "duration": 90,
                            "format":   "mp3",
                        },
                    )
            except Exception:
                pass  # Fall through to Freesound

        # ── Tier 2: Freesound API (library search, real downloadable audio) ───
        genre_queries = {
            "shooter":       "action electronic game music",
            "tycoon":        "upbeat corporate background music",
            "rpg":           "fantasy adventure orchestral",
            "platformer":    "fun cheerful upbeat game loop",
            "obby":          "energetic upbeat parkour music",
            "survival":      "ambient atmospheric wilderness",
            "tower_defense": "epic strategy battle music",
            "racing":        "fast paced racing electronic",
            "puzzle":        "calm relaxing puzzle ambient",
            "horror":        "dark scary horror atmospheric",
            "idle":          "relaxing idle game ambient loop",
            "fighting":      "intense fighting game battle music",
            "simulator":     "lighthearted fun cartoon music",
            "sandbox":       "adventure exploration music",
            "battle_royale": "intense battle royale action",
            "sports":        "upbeat sports arena music",
            "stealth":       "tense spy thriller ambient music",
        }
        query = genre_queries.get(self.genre, "background game music")

        if _HTTPX and FREESOUND_API_KEY:
            try:
                async with httpx.AsyncClient(timeout=15.0) as client:
                    r = await client.get(
                        "https://freesound.org/apiv2/search/text/",
                        params={
                            "query":    query,
                            "token":    FREESOUND_API_KEY,
                            "fields":   "id,name,previews,duration,license",
                            "filter":   "duration:[30 TO 300] license:\"Attribution\" OR license:\"Creative Commons 0\"",
                            "page_size": 5,
                            "sort":     "rating_desc",
                        },
                    )
                    r.raise_for_status()
                    sounds = r.json().get("results", [])
                    if sounds:
                        best        = sounds[0]
                        preview_url = best.get("previews", {}).get("preview-hq-mp3", "")
                        if preview_url:
                            out_path = ASSET_OUTPUT_DIR / self.job.id / "audio" / "background_music.mp3"
                            out_path.parent.mkdir(parents=True, exist_ok=True)
                            audio_r = await client.get(preview_url, timeout=30.0)
                            out_path.write_bytes(audio_r.content)
                            return AssetResult(
                                asset_type="audio", name="background_music",
                                local_path=str(out_path), url=preview_url,
                                metadata={
                                    "source":   "freesound",
                                    "query":    query,
                                    "sound_id": best.get("id"),
                                    "name":     best.get("name"),
                                    "license":  best.get("license"),
                                    "duration": best.get("duration"),
                                },
                            )
            except Exception:
                pass

        # ── Tier 3: Prompt file for manual generation ─────────────────────────
        prompt_path = ASSET_OUTPUT_DIR / self.job.id / "audio" / "background_music.prompt.txt"
        prompt_path.parent.mkdir(parents=True, exist_ok=True)
        prompt_path.write_text(
            f"AI Music prompt for '{self.title}' ({self.genre} game):\n{music_prompt}\n\n"
            "Set REPLICATE_API_TOKEN (funded tier) for Replicate MusicGen (best).\n"
            "Set STABLE_AUDIO_API_KEY (platform.stability.ai) for Stability AI music.\n"
            "Set FREESOUND_API_KEY (freesound.org) for library-based music."
        )
        return AssetResult(
            asset_type="audio", name="background_music",
            local_path=str(prompt_path),
            metadata={"prompt": music_prompt, "status": "prompt_only",
                      "note": "Set a REAL audio key for automatic music generation"},
        )


    def _get_sfx_prompts(self) -> list:
        """Return sound effect prompts for this genre using stable_audio_client presets."""
        from core.stable_audio_client import get_sfx_list
        return get_sfx_list(self.genre)

    async def _gen_sfx(self, sfx_name: str, sfx_prompt: str) -> AssetResult:
        """
        Generate a sound effect.
        Priority:
          1. ElevenLabs Sound Effects API — highest quality, instant
          2. Stable Audio (Stability AI)  — AI-generated SFX fallback
          3. Replicate (Kokoro voice)     — real key auto-activates
          4. Freesound API                — real CC0/CC-BY sample
          5. Prompt file                  — manual fallback
        """
        out_dir = ASSET_OUTPUT_DIR / self.job.id / "audio" / "sfx"
        out_dir.mkdir(parents=True, exist_ok=True)

        # ── Tier 1: ElevenLabs Sound Effects API ─────────────────────────────
        if _HTTPX and ELEVENLABS_API_KEY:
            try:
                async with httpx.AsyncClient(timeout=30.0) as client:
                    r = await client.post(
                        "https://api.elevenlabs.io/v1/sound-generation",
                        headers={
                            "xi-api-key":   ELEVENLABS_API_KEY,
                            "Content-Type": "application/json",
                            "Accept":       "audio/mpeg",
                        },
                        json={
                            "text":              sfx_prompt,
                            "duration_seconds":  None,  # let ElevenLabs infer from prompt
                            "prompt_influence":  0.3,
                        },
                    )
                    if r.status_code == 200 and r.content:
                        out_path = out_dir / f"{sfx_name}.mp3"
                        out_path.write_bytes(r.content)
                        return AssetResult(
                            asset_type="sfx", name=sfx_name,
                            local_path=str(out_path),
                            metadata={"source": "elevenlabs", "prompt": sfx_prompt},
                        )
            except Exception:
                pass  # Fall through to Stable Audio

        # ── Tier 2: Stable Audio (AI SFX) ────────────────────────────────────
        if STABLE_AUDIO_API_KEY:
            try:
                from core.stable_audio_client import generate_audio
                # Parse duration hint from prompt (e.g. "...0.5 seconds")
                import re as _re
                dur_match = _re.search(r"([d.]+)s*second", sfx_prompt)
                duration  = float(dur_match.group(1)) if dur_match else 2.0
                duration  = max(0.5, min(duration, 10.0))

                audio_bytes = await generate_audio(
                    prompt=sfx_prompt,
                    duration_s=duration,
                    output_format="mp3",
                )
                if audio_bytes:
                    out_path = out_dir / f"{sfx_name}.mp3"
                    out_path.write_bytes(audio_bytes)
                    return AssetResult(
                        asset_type="sfx", name=sfx_name,
                        local_path=str(out_path),
                        metadata={"source": "stable_audio", "prompt": sfx_prompt},
                    )
            except Exception:
                pass

        # ── Tier 3: Replicate (Kokoro voice) — real key auto-activates ───────
        if REPLICATE_API_TOKEN:
            try:
                from core.replicate_client import generate
                clip = await generate(
                    "voice",
                    {"text": sfx_prompt[:100], "voice": "af_bella", "speed": 1.0},
                    output_suffix=".wav",
                    timeout_s=240,
                    dest_subdir="sfx",
                )
                out_path = out_dir / f"{sfx_name}.wav"
                out_path.parent.mkdir(parents=True, exist_ok=True)
                out_path.write_bytes(clip.read_bytes())
                return AssetResult(
                    asset_type="sfx", name=sfx_name,
                    local_path=str(out_path),
                    metadata={"source": "replicate_kokoro", "prompt": sfx_prompt},
                )
            except Exception:
                pass  # free-tier throttle or network — fall through

        # ── Tier 4: Freesound (real CC0/CC-BY sample) — activate with key ────
        if _HTTPX and FREESOUND_API_KEY:
            try:
                async with httpx.AsyncClient(timeout=20.0) as client:
                    q = _re.sub(r"[^a-z0-9 ]+", " ", sfx_prompt.lower()).strip()
                    r = await client.get(
                        "https://freesound.org/apiv2/search/text/",
                        params={
                            "query": q or sfx_name.replace("_", " "),
                            "token": FREESOUND_API_KEY,
                            "fields": "id,name,previews,license",
                            "filter": 'license:"Creative Commons 0" OR license:"Attribution"',
                            "page_size": 3,
                            "sort": "score",
                        },
                    )
                    r.raise_for_status()
                    sounds = r.json().get("results", [])
                    if sounds:
                        url = sounds[0].get("previews", {}).get("preview-hq-mp3", "")
                        if url:
                            audio = await client.get(url, timeout=30.0)
                            out_path.mkdir(parents=True, exist_ok=True)
                            out_path = out_dir / f"{sfx_name}.mp3"
                            out_path.write_bytes(audio.content)
                            return AssetResult(
                                asset_type="sfx", name=sfx_name,
                                local_path=str(out_path), url=url,
                                metadata={
                                    "source": "freesound",
                                    "query": q,
                                    "sound_id": sounds[0].get("id"),
                                    "name": sounds[0].get("name"),
                                    "license": sounds[0].get("license"),
                                },
                            )
            except Exception:
                pass

        # ── Tier 5: Prompt file ───────────────────────────────────────────────
        prompt_path = out_dir / f"{sfx_name}.prompt.txt"
        prompt_path.write_text(
            f"SFX prompt: {sfx_prompt}\n"
            "Set ELEVENLABS_API_KEY for ElevenLabs Sound Effects (best quality).\n"
            "Set STABLE_AUDIO_API_KEY for Stability AI SFX generation.\n"
            "Set FREESOUND_API_KEY for real CC0/CC-BY SFX samples.\n"
            "Set REPLICATE_API_TOKEN (with funded tier) for Replicate voice/SFX."
        )
        return AssetResult(
            asset_type="sfx", name=sfx_name,
            local_path=str(prompt_path),
            metadata={"prompt": sfx_prompt, "status": "prompt_only"},
        )


def get_asset_job(job_id: str) -> Optional[AssetJob]:
    return _asset_jobs.get(job_id)


def list_asset_jobs() -> List[Dict]:
    return [j.to_dict() for j in _asset_jobs.values()]

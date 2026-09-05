"""
core/game_genre_profile.py
==========================
GameGenreProfile — auto-detected from GDD content, drives all downstream generators.
Every conductor, validator, and generator branches on this single config object.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Literal, List, Optional


GameGenre = Literal[
    "space_mmo",
    "fantasy_mmorpg",
    "sci_fi_shooter",
    "battle_royale",
    "city_builder_4x",
    "moba",
    "card_game",
    "survival",
    "racing",
    # ── Single-player / session-based browser-game genres ──
    # Canonical targets of the conductor pipeline (see games/ outputs).
    # Without profiles here, get_profile() falls back to the empty default
    # whose 'main_menu'-only scene floor contradicts what the builder
    # scaffolds (MainMenu + Game + GameOver), so the L1 scene_flow check
    # FAILs every frontend unit and parks the build.
    "platformer",
    "shooter",
    "rpg",
    "maze",
    "breakout",
    "snake",
    "unknown",
]

CombatStyle = Literal["realtime", "turnbased", "hybrid", "none"]
ServerArch = Literal["microservices", "monolith", "session_based", "p2p"]
FrontendEngine = Literal["phaser", "godot", "threejs", "unity_webgl", "react_only"]


@dataclass
class FrontendScene:
    """One scene/screen in the game's frontend, engine-agnostic.

    `transitions_to` names OTHER scene keys (the DAG) so the pipeline can
    validate every scene.start/change_scene_to_file target against the graph
    instead of letting the generator invent dangling scene names mid-build.
    """
    key: str
    transitions_to: List[str] = field(default_factory=list)
    api_deps: List[str] = field(default_factory=list)   # endpoints this scene's UI needs
    is_overlay: bool = False                            # HUD/panels live above scenes


@dataclass
class FrontendPlan:
    """Declared scene graph for a game: what the frontend MUST contain.

    This is the frontend analogue of openapi.yaml — a FIRST-CLASS contract the
    decomposer emits up front and the frontend unit implements against. The
    scene inventory stops being an LLM improvisation and becomes a specified,
    gate-checked DAG (see FrontendScene.transitions_to).
    """
    scenes: List[FrontendScene] = field(default_factory=list)
    boot: str = "MainMenu"
    engine: str = "godot"           # godot | phaser | threejs | roblox
    scale: str = "small"

    def scene_keys(self) -> set:
        return {s.key for s in self.scenes}

    def transitions(self) -> dict[str, list[str]]:
        return {s.key: list(s.transitions_to) for s in self.scenes}

    def to_dict(self) -> dict:
        return {
            "boot": self.boot,
            "engine": self.engine,
            "scale": self.scale,
            "scenes": [
                {**{"key": s.key, "transitions_to": s.transitions_to,
                    "api_deps": s.api_deps},
                 **({"is_overlay": True} if s.is_overlay else {})}
                for s in self.scenes
            ],
        }


@dataclass
class GameGenreProfile:
    genre: GameGenre = "unknown"
    world_persistence: bool = True          # persistent world vs session-based
    has_economy: bool = False               # run economy simulator
    has_crafting: bool = False
    has_factions: bool = False              # nations, guilds, alliances
    has_player_housing: bool = False
    has_pvp: bool = False
    has_pve: bool = False
    combat_style: CombatStyle = "realtime"
    server_arch: ServerArch = "microservices"
    frontend_engine: FrontendEngine = "threejs"
    num_backend_services: int = 4           # how many microservices to generate
    backend_services: List[str] = field(default_factory=list)
    ui_screens: List[str] = field(default_factory=list)
    frontend_plan: FrontendPlan = field(default_factory=FrontendPlan)
    max_concurrent_players: int = 1000
    uses_websocket: bool = True
    uses_matchmaking: bool = False
    uses_instancing: bool = False           # dungeon/battle instances
    simulation_tick_ms: int = 100           # server tick rate

    def to_conductor_context(self) -> dict:
        return {
            "genre": self.genre,
            "world_persistence": self.world_persistence,
            "has_economy": self.has_economy,
            "has_crafting": self.has_crafting,
            "has_factions": self.has_factions,
            "combat_style": self.combat_style,
            "server_arch": self.server_arch,
            "frontend_engine": self.frontend_engine,
            "backend_services": self.backend_services,
            "ui_screens": self.ui_screens,
            "frontend_plan": self.frontend_plan.to_dict(),
            "max_concurrent_players": self.max_concurrent_players,
            "uses_websocket": self.uses_websocket,
            "uses_matchmaking": self.uses_matchmaking,
            "simulation_tick_ms": self.simulation_tick_ms,
        }


_OVERLAY_HINTS = ("hud", "chat", "minimap", "hotbar", "abilities", "inventory_hud",
                  "combat_hud", "stats_hud", "event_log", "timer", "leaderboard")


def _classify_screens(screens: list[str]) -> tuple[list[str], list[str]]:
    """Split ui_screens into navigable scenes vs persistent overlays."""
    scenes, overlays = [], []
    for s in screens:
        (overlays if any(h in s for h in _OVERLAY_HINTS) else scenes).append(s)
    return scenes, overlays


def plan_from_screens(screens: list[str], engine: str, boot: str = "main_menu",
                      scale: str = "small") -> FrontendPlan:
    """Build a sensible default FrontendPlan from a profile's ui_screens list.

    Scenes are wired as a simple graph: boot scene -> each headless gameplay
    scene, gameplay scenes interconnectable; overlays stay persistent above.
    The decomposer refines this from the actual spec text; this is only the
    deterministic baseline (so a game can never fall below the genre floor).
    """
    scenes, overlays = _classify_screens(screens)
    if not scenes:
        scenes = ["main_menu"]
    if boot not in scenes and scenes:
        boot = scenes[0]

    plan_scenes: list[FrontendScene] = []
    headless = [s for s in scenes if s != boot]
    boot_s = FrontendScene(key=boot, transitions_to=headless)
    plan_scenes.append(boot_s)
    # Other scenes: default transitions -> boot (a back/home path) + any later
    # gameplay scene (a loose progression hint).
    for i, sc in enumerate(headless):
        t = [boot]
        if i + 1 < len(headless):
            t.append(headless[i + 1])
        plan_scenes.append(FrontendScene(key=sc, transitions_to=list(dict.fromkeys(t))))
    # Overlays are persistent, not navigated to.
    plan_scenes += [FrontendScene(key=o, is_overlay=True) for o in overlays]
    return FrontendPlan(scenes=plan_scenes, boot=boot, engine=engine, scale=scale)


# ── Canonical profiles ───────────────────────────────────────────────────────

PROFILES: dict[GameGenre, GameGenreProfile] = {

    "space_mmo": GameGenreProfile(
        genre="space_mmo",
        world_persistence=True,
        has_economy=True,
        has_crafting=True,
        has_factions=True,
        has_pvp=True,
        has_pve=True,
        combat_style="realtime",
        server_arch="microservices",
        frontend_engine="threejs",
        num_backend_services=4,
        backend_services=["game_server", "database_server", "account_server", "business_server"],
        ui_screens=["galaxy_map", "system_view", "combat_hud", "fitting_screen",
                    "market", "nation_panel", "hangar", "chat"],
        frontend_plan=plan_from_screens(
            ["galaxy_map", "system_view", "combat_hud", "fitting_screen",
             "market", "nation_panel", "hangar", "chat"],
            engine="threejs", boot="galaxy_map", scale="epic"),
        max_concurrent_players=10000,
        uses_websocket=True,
        simulation_tick_ms=100,
    ),

    "fantasy_mmorpg": GameGenreProfile(
        genre="fantasy_mmorpg",
        world_persistence=True,
        has_economy=True,
        has_crafting=True,
        has_factions=True,
        has_pvp=True,
        has_pve=True,
        has_player_housing=True,
        combat_style="realtime",
        server_arch="microservices",
        frontend_engine="godot",
        num_backend_services=4,
        backend_services=["world_server", "combat_server", "social_server", "economy_server"],
        ui_screens=["world_map", "inventory", "character_sheet", "skill_tree",
                    "quest_log", "auction_house", "guild_panel", "combat_hud"],
        frontend_plan=plan_from_screens(
            ["world_map", "inventory", "character_sheet", "skill_tree",
             "quest_log", "auction_house", "guild_panel", "combat_hud"],
            engine="godot", boot="world_map", scale="epic"),
        max_concurrent_players=5000,
        uses_websocket=True,
        uses_instancing=True,
        simulation_tick_ms=50,
    ),

    "sci_fi_shooter": GameGenreProfile(
        genre="sci_fi_shooter",
        world_persistence=False,
        has_economy=True,
        has_pvp=True,
        has_pve=True,
        combat_style="realtime",
        server_arch="session_based",
        frontend_engine="godot",
        num_backend_services=3,
        backend_services=["matchmaking_server", "game_server", "progression_server"],
        ui_screens=["main_menu", "loadout", "matchmaking", "combat_hud", "scoreboard",
                    "progression", "store"],
        frontend_plan=plan_from_screens(
            ["main_menu", "loadout", "matchmaking", "combat_hud", "scoreboard",
             "progression", "store"],
            engine="godot", boot="main_menu", scale="medium"),
        max_concurrent_players=100,
        uses_websocket=True,
        uses_matchmaking=True,
        uses_instancing=True,
        simulation_tick_ms=30,
    ),

    "battle_royale": GameGenreProfile(
        genre="battle_royale",
        world_persistence=False,
        has_economy=False,
        has_pvp=True,
        combat_style="realtime",
        server_arch="session_based",
        frontend_engine="godot",
        num_backend_services=3,
        backend_services=["matchmaking_server", "game_server", "stats_server"],
        ui_screens=["main_menu", "lobby", "map", "inventory_hud", "circle_timer",
                    "end_screen", "leaderboard"],
        frontend_plan=plan_from_screens(
            ["main_menu", "lobby", "map", "inventory_hud", "circle_timer",
             "end_screen", "leaderboard"],
            engine="godot", boot="main_menu", scale="medium"),
        max_concurrent_players=100,
        uses_websocket=True,
        uses_matchmaking=True,
        simulation_tick_ms=30,
    ),

    "city_builder_4x": GameGenreProfile(
        genre="city_builder_4x",
        world_persistence=True,
        has_economy=True,
        has_crafting=True,
        has_factions=True,
        has_pvp=True,
        combat_style="turnbased",
        server_arch="monolith",
        frontend_engine="phaser",
        num_backend_services=1,
        backend_services=["game_server"],
        ui_screens=["world_map", "city_view", "research_tree", "diplomacy",
                    "military", "economy_panel", "event_log"],
        frontend_plan=plan_from_screens(
            ["world_map", "city_view", "research_tree", "diplomacy",
             "military", "economy_panel", "event_log"],
            engine="phaser", boot="world_map", scale="large"),
        max_concurrent_players=500,
        uses_websocket=True,
        simulation_tick_ms=1000,
    ),

    "moba": GameGenreProfile(
        genre="moba",
        world_persistence=False,
        has_economy=False,
        has_pvp=True,
        has_pve=False,
        combat_style="realtime",
        server_arch="session_based",
        frontend_engine="phaser",
        num_backend_services=2,
        backend_services=["matchmaking_server", "game_server"],
        ui_screens=["main_menu", "hero_select", "shop", "minimap_hud",
                    "abilities_bar", "scoreboard", "end_screen"],
        frontend_plan=plan_from_screens(
            ["main_menu", "hero_select", "shop", "minimap_hud",
             "abilities_bar", "scoreboard", "end_screen"],
            engine="phaser", boot="main_menu", scale="medium"),
        max_concurrent_players=10,
        uses_websocket=True,
        uses_matchmaking=True,
        simulation_tick_ms=30,
    ),

    "survival": GameGenreProfile(
        genre="survival",
        world_persistence=True,
        has_economy=True,
        has_crafting=True,
        has_pvp=True,
        has_pve=True,
        combat_style="realtime",
        server_arch="monolith",
        frontend_engine="godot",
        num_backend_services=2,
        backend_services=["game_server", "persistence_server"],
        ui_screens=["world", "inventory", "crafting", "map", "stats_hud", "chat"],
        frontend_plan=plan_from_screens(
            ["world", "inventory", "crafting", "map", "stats_hud", "chat"],
            engine="godot", boot="world", scale="medium"),
        max_concurrent_players=200,
        uses_websocket=True,
        simulation_tick_ms=100,
    ),

    "card_game": GameGenreProfile(
        genre="card_game",
        world_persistence=False,
        has_economy=True,
        has_pvp=True,
        combat_style="turnbased",
        server_arch="session_based",
        frontend_engine="phaser",
        num_backend_services=2,
        backend_services=["matchmaking_server", "game_server"],
        ui_screens=["main_menu", "deck_builder", "matchmaking", "battle_field",
                    "collection", "shop", "leaderboard"],
        frontend_plan=plan_from_screens(
            ["main_menu", "deck_builder", "matchmaking", "battle_field",
             "collection", "shop", "leaderboard"],
            engine="phaser", boot="main_menu", scale="small"),
        max_concurrent_players=2,
        uses_websocket=True,
        uses_matchmaking=True,
        simulation_tick_ms=0,
    ),

    # ── Single-player / session-based browser-game genres ────────────────────
    # These are the canonical targets of the conductor's platformer/shooter/
    # etc. builds. The scene floor (main_menu -> game -> game_over) mirrors
    # what the Phaser scaffolder actually generates, so the L1 scene_flow
    # check and the builder agree on the declared scene inventory.

    "platformer": GameGenreProfile(
        genre="platformer",
        world_persistence=False,
        has_pve=True,
        combat_style="realtime",
        server_arch="session_based",
        frontend_engine="phaser",
        num_backend_services=0,
        backend_services=[],
        ui_screens=["main_menu", "game", "game_over"],
        frontend_plan=plan_from_screens(
            ["main_menu", "game", "game_over"],
            engine="phaser", boot="main_menu", scale="small"),
        max_concurrent_players=1,
        uses_websocket=False,
        uses_matchmaking=False,
        simulation_tick_ms=0,
    ),

    "shooter": GameGenreProfile(
        genre="shooter",
        world_persistence=False,
        has_pve=True,
        combat_style="realtime",
        server_arch="session_based",
        frontend_engine="phaser",
        num_backend_services=0,
        backend_services=[],
        ui_screens=["main_menu", "game", "game_over"],
        frontend_plan=plan_from_screens(
            ["main_menu", "game", "game_over"],
            engine="phaser", boot="main_menu", scale="small"),
        max_concurrent_players=1,
        uses_websocket=False,
        uses_matchmaking=False,
        simulation_tick_ms=0,
    ),

    "rpg": GameGenreProfile(
        genre="rpg",
        world_persistence=False,
        has_pve=True,
        combat_style="realtime",
        server_arch="session_based",
        frontend_engine="phaser",
        num_backend_services=0,
        backend_services=[],
        ui_screens=["main_menu", "game", "game_over", "inventory"],
        frontend_plan=plan_from_screens(
            ["main_menu", "game", "game_over", "inventory"],
            engine="phaser", boot="main_menu", scale="small"),
        max_concurrent_players=1,
        uses_websocket=False,
        uses_matchmaking=False,
        simulation_tick_ms=0,
    ),

    "maze": GameGenreProfile(
        genre="maze",
        world_persistence=False,
        has_pve=True,
        combat_style="realtime",
        server_arch="session_based",
        frontend_engine="phaser",
        num_backend_services=0,
        backend_services=[],
        ui_screens=["main_menu", "game", "game_over"],
        frontend_plan=plan_from_screens(
            ["main_menu", "game", "game_over"],
            engine="phaser", boot="main_menu", scale="small"),
        max_concurrent_players=1,
        uses_websocket=False,
        uses_matchmaking=False,
        simulation_tick_ms=0,
    ),

    "breakout": GameGenreProfile(
        genre="breakout",
        world_persistence=False,
        has_pve=True,
        combat_style="realtime",
        server_arch="session_based",
        frontend_engine="phaser",
        num_backend_services=0,
        backend_services=[],
        ui_screens=["main_menu", "game", "game_over"],
        frontend_plan=plan_from_screens(
            ["main_menu", "game", "game_over"],
            engine="phaser", boot="main_menu", scale="small"),
        max_concurrent_players=1,
        uses_websocket=False,
        uses_matchmaking=False,
        simulation_tick_ms=0,
    ),

    "snake": GameGenreProfile(
        genre="snake",
        world_persistence=False,
        has_pve=True,
        combat_style="realtime",
        server_arch="session_based",
        frontend_engine="phaser",
        num_backend_services=0,
        backend_services=[],
        ui_screens=["main_menu", "game", "game_over"],
        frontend_plan=plan_from_screens(
            ["main_menu", "game", "game_over"],
            engine="phaser", boot="main_menu", scale="small"),
        max_concurrent_players=1,
        uses_websocket=False,
        uses_matchmaking=False,
        simulation_tick_ms=0,
    ),
}


def get_profile(genre: GameGenre) -> GameGenreProfile:
    return PROFILES.get(genre, GameGenreProfile(genre=genre))


# ── Keyword-based auto-detection ─────────────────────────────────────────────

_GENRE_SIGNALS: list[tuple[GameGenre, list[str]]] = [
    ("space_mmo",       ["space", "galaxy", "starship", "fleet", "solar system", "asteroid",
                         "warp", "faction", "empire", "mining", "station", "orbit"]),
    ("fantasy_mmorpg",  ["dungeon", "dragon", "spell", "guild", "quest", "potion", "sword",
                         "wizard", "elf", "dwarf", "orc", "castle", "raid", "talent tree"]),
    ("sci_fi_shooter",  ["fps", "shooter", "squad", "loadout", "ability", "respawn",
                         "season", "operator", "tactical", "extraction", "space shooter", "space shooter"]),
    ("battle_royale",   ["battle royale", "last player standing", "shrinking zone",
                         "loot", "airdrop", "circle", "squad wipe"]),
    ("city_builder_4x", ["city", "civilization", "research tree", "worker", "production",
                         "diplomacy", "hex", "tile", "era", "turn-based"]),
    ("moba",            ["moba", "lanes", "tower", "minion", "jungle", "hero", "nexus",
                         "draft", "support", "carry", "ganking"]),
    ("survival",        ["survival", "hunger", "thirst", "crafting", "base building",
                         "zombie", "permadeath", "day cycle", "stamina"]),
    ("card_game",       ["card", "deck", "mana", "draw", "hand", "graveyard", "legendary card",
                         "spell card", "creature card", "turn-based"]),
]


def detect_genre(gdd_text: str) -> GameGenre:
    text_lower = gdd_text.lower()
    scores: dict[GameGenre, int] = {}
    for genre, signals in _GENRE_SIGNALS:
        score = sum(1 for s in signals if s in text_lower)
        if score:
            scores[genre] = score
    if not scores:
        return "unknown"
    return max(scores, key=lambda g: scores[g])


def profile_from_gdd(gdd_text: str, overrides: dict | None = None) -> GameGenreProfile:
    genre = detect_genre(gdd_text)
    profile = get_profile(genre)
    if overrides:
        for k, v in overrides.items():
            if hasattr(profile, k):
                setattr(profile, k, v)
    return profile

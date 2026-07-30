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
    "unknown",
]

CombatStyle = Literal["realtime", "turnbased", "hybrid", "none"]
ServerArch = Literal["microservices", "monolith", "session_based", "p2p"]
FrontendEngine = Literal["phaser", "godot", "threejs", "unity_webgl", "react_only"]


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
            "max_concurrent_players": self.max_concurrent_players,
            "uses_websocket": self.uses_websocket,
            "uses_matchmaking": self.uses_matchmaking,
            "simulation_tick_ms": self.simulation_tick_ms,
        }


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
        max_concurrent_players=2,
        uses_websocket=True,
        uses_matchmaking=True,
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
                         "season", "operator", "tactical", "extraction"]),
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

"""
GameSpecIR — Contract A: Canonical Intermediate Representation
==============================================================
This is the single source of truth for all game specifications.
All CCs (CC1-CC4) code against these exact shapes.
"""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import List, Optional, Dict, Any


@dataclass
class DomainEntry:
    """One active domain from domain_registry/"""
    name: str           # matches domain_registry/ filename exactly
    config: Dict[str, Any]  # extracted from spec, validated against domain's schema
    tier_min: int


@dataclass
class NumericTable:
    """Verbatim numeric data from spec — never summarised"""
    name: str           # e.g. "enemy_stats", "item_costs", "damage_table", "unit_speeds"
    rows: List[Dict[str, Any]]  # verbatim row data — keys are column headers


@dataclass
class EntityEntry:
    """Every named entity (enemy type, item, building, NPC, ship class, ...)"""
    id: str             # snake_case stable id, e.g. "goblin_enemy", "health_potion", "frigate", "archer_unit"
    name: str           # display name
    domain: str         # which domain owns this entity
    needs_sprite: bool
    needs_model_3d: bool
    needs_audio: bool
    properties: Dict[str, Any]  # everything else from the spec


@dataclass
class ServiceEntry:
    """Populated at tier >= 2 — one per microservice"""
    id: str
    name: str
    domains: List[str]  # which domains live in this service


@dataclass
class RobloxIR:
    """Platform-specific: Roblox"""
    datastores: List[str] = field(default_factory=list)      # DataStore keys used
    remote_events: List[str] = field(default_factory=list)   # RemoteEvent names
    remote_functions: List[str] = field(default_factory=list)  # RemoteFunction names
    game_passes: List[Dict[str, Any]] = field(default_factory=list)  # {name, price_robux, perks[]}
    dev_products: List[Dict[str, Any]] = field(default_factory=list)
    services_used: List[str] = field(default_factory=list)   # Studio services: ServerScriptService, etc.


@dataclass
class OpenWorldIR:
    """Platform-specific: Open World games"""
    map_size_km: float = 0.0
    chunk_size_m: float = 0.0
    biomes: List[str] = field(default_factory=list)
    poi_types: List[str] = field(default_factory=list)   # point-of-interest categories
    procedural: bool = False
    fast_travel: bool = False


@dataclass
class RTSIR:
    """Platform-specific: RTS games"""
    factions: List[str] = field(default_factory=list)
    unit_types: List[str] = field(default_factory=list)  # cross-referenced with entities[]
    pathfinding_algo: str = "astar"   # "astar" | "flowfield"
    fog_of_war: bool = False
    tech_tree_depth: int = 0
    max_concurrent_units: int = 0


@dataclass
class GameSpecIR:
    """
    Canonical Intermediate Representation for any game specification.
    Produced by CC1's spec_extractor.py, consumed by CC2, CC3, CC4.
    """
    # Core identity
    tier: int = 0                          # 0-4, derived (never a separate classifier call)
    platforms: List[str] = field(default_factory=list)   # ["roblox", "godot", "phaser", "pygame", "unity"]
    genres: List[str] = field(default_factory=list)      # ["mmo", "rts", "open_world", "rpg", "tycoon", ...]

    # Domain taxonomy
    domains: List[DomainEntry] = field(default_factory=list)  # one per active domain from domain_registry/

    # Structured data (NEVER summarised — always verbatim from spec)
    numeric_tables: List[NumericTable] = field(default_factory=list)  # stats, damage tables, unit costs, economy values
    entities: List[EntityEntry] = field(default_factory=list)         # every named entity
    services: List[ServiceEntry] = field(default_factory=list)        # populated at tier >= 2

    # Platform-specific blobs (None if platform not in use)
    roblox: Optional[RobloxIR] = None
    open_world: Optional[OpenWorldIR] = None
    rts: Optional[RTSIR] = None
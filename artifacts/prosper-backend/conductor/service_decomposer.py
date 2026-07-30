"""
Service Decomposer — CC2 Phase 2
================================
Splits GameSpecIR into services at tier 2+.
Tier 0-1 games remain single-service (existing behavior).
"""
from typing import List, Optional
from dataclasses import dataclass
from .models import Unit, UnitKind


@dataclass
class Service:
    """A service containing multiple systems/units."""
    id: str
    name: str
    systems: List[Unit]


@dataclass
class ServiceEntry:
    """Service entry from GameSpecIR."""
    id: str
    name: str
    domains: List[str]


def filter_ir_to_service(ir: 'GameSpecIR', service: ServiceEntry) -> 'GameSpecIR':
    """
    Filter GameSpecIR to only include data relevant to a specific service.
    Creates a service-specific view of the IR.
    """
    from copy import deepcopy

    # Create a filtered copy of the IR
    filtered_ir = deepcopy(ir)

    # Filter domains to only those in this service
    filtered_ir.domains = [
        domain for domain in ir.domains
        if domain.name in service.domains
    ]

    # Filter entities to only those in service domains
    filtered_ir.entities = [
        entity for entity in ir.entities
        if entity.domain in service.domains
    ]

    # For now, keep all numeric tables (they might be referenced cross-service)
    # In future, we could filter to only tables used by this service's domains

    return filtered_ir


def single_service_wrapping_all_domains(ir: 'GameSpecIR') -> Service:
    """
    For tier 0-1 games: wrap all systems in a single service.
    This maintains backward compatibility with existing behavior.
    """
    # Import here to avoid circular imports
    from .decomposer import Decomposer
    from .orchestrator_client import OrchestratorClient

    # Create a decomposer and get all units
    client = OrchestratorClient()
    decomposer = Decomposer(client)

    # Convert GameSpecIR to ProjectSpec for compatibility
    project_spec = create_project_spec_from_ir(ir)
    plan = decomposer.plan(project_spec)

    return Service(
        id="main_service",
        name="Main Game Service",
        systems=plan.units
    )


def decompose_into_services(ir: 'GameSpecIR') -> List[Service]:
    """
    Main entry point: decompose GameSpecIR into services.

    - Tier 0-1: single service (backward compatible)
    - Tier 2+: one service per ir.services[] entry
    """
    if ir.tier < 2:
        return [single_service_wrapping_all_domains(ir)]

    # Tier 2+: split by ir.services[]
    services = []
    for svc in ir.services:
        service_ir = filter_ir_to_service(ir, svc)
        systems = decompose_service_ir(service_ir)
        services.append(Service(id=svc.id, name=svc.name, systems=systems))

    return services


def decompose_service_ir(service_ir: 'GameSpecIR') -> List[Unit]:
    """
    Decompose a service-specific IR into units.
    Uses the existing system decomposer logic but with service-specific context.
    """
    # Import here to avoid circular imports
    from .decomposer import Decomposer, GameDecomposer
    from .orchestrator_client import OrchestratorClient

    # For now, use the existing decomposer logic
    # In future, this could be enhanced with service-specific prompts
    client = OrchestratorClient()
    decomposer = Decomposer(client)

    # Convert to ProjectSpec
    project_spec = create_project_spec_from_ir(service_ir)
    plan = decomposer.plan(project_spec)

    # Set domain and platform on all units
    for unit in plan.units:
        unit.domain = determine_domain_for_unit(unit, service_ir)
        unit.platform = service_ir.platforms[0] if service_ir.platforms else "generic"

    return plan.units


def determine_domain_for_unit(unit: Unit, ir: 'GameSpecIR') -> str:
    """
    Determine which domain a unit belongs to based on its content and the IR.
    """
    # Check unit title/summary for domain keywords
    unit_text = (unit.title + " " + unit.summary).lower()

    # Map keywords to domains
    domain_keywords = {
        'combat': ['combat', 'weapon', 'damage', 'attack', 'defense'],
        'economy': ['economy', 'currency', 'shop', 'trade', 'market'],
        'inventory': ['inventory', 'item', 'loot', 'equipment'],
        'ai_npcs': ['ai', 'npc', 'behavior', 'dialogue'],
        'world_server': ['world', 'server', 'network', 'multiplayer'],
        'auth_persistence': ['auth', 'login', 'session', 'jwt', 'persistence'],
        'guilds': ['guild', 'clan', 'group'],
        'nations': ['nation', 'faction', 'diplomacy'],
        'fleet': ['fleet', 'ship', 'formation'],
        'roblox_services': ['roblox', 'datastore', 'remote'],
        'roblox_monetization': ['pass', 'product', 'robux'],
        'open_world_chunks': ['chunk', 'terrain', 'biome'],
        'rts_units': ['unit', 'rts', 'army'],
        'rts_pathfinding': ['pathfinding', 'astar', 'flowfield'],
        'assets': ['asset', 'sprite', 'model', 'audio']
    }

    # Find matching domain
    for domain, keywords in domain_keywords.items():
        if any(keyword in unit_text for keyword in keywords):
            # Check if this domain is active in the IR
            if any(d.name == domain for d in ir.domains):
                return domain

    # Default to the first domain or 'generic'
    return ir.domains[0].name if ir.domains else "generic"


def create_project_spec_from_ir(ir: 'GameSpecIR') -> 'ProjectSpec':
    """
    Convert GameSpecIR to ProjectSpec for compatibility with existing decomposer.
    """
    from .models import ProjectSpec

    # Build description from IR components
    description_parts = []

    if ir.genres:
        description_parts.append(f"Genre: {', '.join(ir.genres)}")

    if ir.platforms:
        description_parts.append(f"Platforms: {', '.join(ir.platforms)}")

    # Add domain information
    if ir.domains:
        domain_names = [d.name for d in ir.domains]
        description_parts.append(f"Domains: {', '.join(domain_names)}")

    # Add key numeric tables
    if ir.numeric_tables:
        table_info = []
        for table in ir.numeric_tables[:3]:  # Limit to first 3 tables
            table_info.append(f"{table.name} ({len(table.rows)} rows)")
        if table_info:
            description_parts.append(f"Numeric tables: {', '.join(table_info)}")

    # Add entity count
    if ir.entities:
        description_parts.append(f"Entities: {len(ir.entities)} defined")

    # Add platform-specific info
    if hasattr(ir, 'roblox') and ir.roblox:
        description_parts.append(f"Roblox: {len(ir.roblox.datastores)} datastores, {len(ir.roblox.remote_events)} remote events")

    if hasattr(ir, 'open_world') and ir.open_world:
        description_parts.append(f"Open World: {ir.open_world.map_size_km}km map, {len(ir.open_world.biomes)} biomes")

    if hasattr(ir, 'rts') and ir.rts:
        description_parts.append(f"RTS: {len(ir.rts.factions)} factions, {len(ir.rts.unit_types)} unit types")

    description = "\n".join(description_parts)

    return ProjectSpec(
        id="game_spec",
        title=f"Game Build - Tier {ir.tier}",
        one_liner=f"{' '.join(ir.genres)} game for {' '.join(ir.platforms)}",
        description=description,
        constraints=[],
        target_stack={
            "platform": ir.platforms[0] if ir.platforms else "generic",
            "genre": ir.genres[0] if ir.genres else "generic"
        }
    )


# Mock GameSpecIR for type hints (will be replaced with real import)
@dataclass
class GameSpecIR:
    tier: int
    platforms: List[str]
    genres: List[str]
    domains: List['DomainEntry']
    numeric_tables: List['NumericTable']
    entities: List['EntityEntry']
    services: List[ServiceEntry]
    roblox: Optional['RobloxIR'] = None
    open_world: Optional['OpenWorldIR'] = None
    rts: Optional['RTSIR'] = None


@dataclass
class DomainEntry:
    name: str
    config: dict
    tier_min: int


@dataclass
class NumericTable:
    name: str
    rows: List[dict]


@dataclass
class EntityEntry:
    id: str
    name: str
    domain: str
    needs_sprite: bool
    needs_model_3d: bool
    needs_audio: bool
    properties: dict


@dataclass
class RobloxIR:
    datastores: List[str]
    remote_events: List[str]
    remote_functions: List[str]
    game_passes: List[dict]
    dev_products: List[dict]
    services_used: List[str]


@dataclass
class OpenWorldIR:
    map_size_km: float
    chunk_size_m: float
    biomes: List[str]
    poi_types: List[str]
    procedural: bool
    fast_travel: bool


@dataclass
class RTSIR:
    factions: List[str]
    unit_types: List[str]
    pathfinding_algo: str
    fog_of_war: bool
    tech_tree_depth: int
    max_concurrent_units: int
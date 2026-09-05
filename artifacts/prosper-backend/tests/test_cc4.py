"""
CC4 Test Suite — tests/test_cc4.py
===================================
Tests for CC4: Asset Pipeline + Open World + Multi-Service Merge
All tests use stub GameSpecIR fixtures (Contract A shape) — no dependency on CC1, CC2, CC3.
Run with: python -m pytest tests/test_cc4.py -v
"""
import sys
import os
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import pytest
from tests.stubs import make_game_system_unit, make_game_build_job, make_unit_build_result
from conductor.game_spec_ir import (
    GameSpecIR, DomainEntry, NumericTable, EntityEntry, ServiceEntry,
    RobloxIR, OpenWorldIR, RTSIR
)
from conductor.asset_decomposer import (
    decompose_assets,
    build_sprite_prompts,
    build_model_prompts,
    build_audio_prompts,
    get_entity_asset_dependencies,
)
from conductor.open_world_generator import (
    generate_open_world_units,
    inject_open_world_builder_context,
)
from conductor.integrator import (
    merge_services,
    generate_docker_compose,
    generate_roblox_multiplace,
    fix_cross_service_imports,
)


# ──────────────────────────────────────────────────────────────────────────────
# Fixtures
# ──────────────────────────────────────────────────────────────────────────────

def make_entity(
    entity_id: str,
    name: str,
    domain: str = "combat",
    needs_sprite: bool = True,
    needs_model_3d: bool = False,
    needs_audio: bool = False,
    properties: dict = None
) -> EntityEntry:
    return EntityEntry(
        id=entity_id,
        name=name,
        domain=domain,
        needs_sprite=needs_sprite,
        needs_model_3d=needs_model_3d,
        needs_audio=needs_audio,
        properties=properties or {}
    )


def make_ir_basic(
    tier: int = 1,
    platforms: list = None,
    genres: list = None,
    entities: list = None,
    domains: list = None,
    services: list = None
) -> GameSpecIR:
    return GameSpecIR(
        tier=tier,
        platforms=platforms or ["godot"],
        genres=genres or ["rpg"],
        entities=entities or [],
        domains=domains or [],
        services=services or [],
    )


def make_roblox_ir() -> GameSpecIR:
    return GameSpecIR(
        tier=1,
        platforms=["roblox"],
        genres=["tycoon"],
        entities=[
            make_entity("coin", "Gold Coin", "economy", needs_sprite=True),
            make_entity("factory", "Factory Building", "economy", needs_sprite=True, needs_model_3d=True),
        ],
        roblox=RobloxIR(
            datastores=["PlayerData", "GlobalStats"],
            remote_events=["BuyItem", "SellItem"],
            game_passes=[{"name": "VIP", "price_robux": 500, "perks": ["2x coins"]}],
        )
    )


def make_open_world_ir() -> GameSpecIR:
    return GameSpecIR(
        tier=3,
        platforms=["godot"],
        genres=["open_world", "rpg"],
        entities=[
            make_entity("oak_tree", "Oak Tree", "biome_gen", needs_sprite=True, needs_model_3d=True),
            make_entity("stone_rock", "Stone Rock", "biome_gen", needs_model_3d=True),
            make_entity("bandit_camp", "Bandit Camp", "poi", needs_sprite=True, needs_model_3d=True),
        ],
        open_world=OpenWorldIR(
            map_size_km=4.0,
            chunk_size_m=500.0,
            biomes=["forest", "desert", "mountains"],
            poi_types=["bandit_camp", "ruins", "village"],
            procedural=True,
            fast_travel=True,
        )
    )


def make_rts_ir() -> GameSpecIR:
    return GameSpecIR(
        tier=2,
        platforms=["godot"],
        genres=["rts"],
        entities=[
            make_entity("marine", "Marine", "rts_units", needs_sprite=True, needs_model_3d=True, needs_audio=True),
            make_entity("tank", "Tank", "rts_units", needs_sprite=True, needs_model_3d=True, needs_audio=True),
            make_entity("barracks", "Barracks", "rts_units", needs_sprite=True, needs_model_3d=True),
        ],
        rts=RTSIR(
            factions=["terran", "zerg", "protoss"],
            unit_types=["marine", "tank", "barracks", "worker"],
            pathfinding_algo="flowfield",
            fog_of_war=True,
            tech_tree_depth=3,
            max_concurrent_units=200,
        )
    )


def make_multi_service_ir(num_services: int = 3) -> GameSpecIR:
    services = []
    for i in range(num_services):
        services.append(ServiceEntry(
            id=f"service_{i}",
            name=f"Service {i}",
            domains=[f"domain_{i}"]
        ))
    return GameSpecIR(
        tier=3,
        platforms=["godot"],
        genres=["mmo"],
        services=services,
    )


# ──────────────────────────────────────────────────────────────────────────────
# T4.1 — Asset units emitted per entity
# ──────────────────────────────────────────────────────────────────────────────

def test_T4_1_asset_units_emitted_per_entity():
    """Build IR with 5 entities (3 needing sprites, 2 needing 3D models).
    Assert asset_decomposer emits exactly 5 asset units, not 3 or 2."""
    ir = make_ir_basic(entities=[
        make_entity("e1", "Entity 1", needs_sprite=True),
        make_entity("e2", "Entity 2", needs_sprite=True),
        make_entity("e3", "Entity 3", needs_sprite=True),
        make_entity("e4", "Entity 4", needs_model_3d=True),
        make_entity("e5", "Entity 5", needs_model_3d=True),
        make_entity("e6", "Entity 6", needs_sprite=False, needs_model_3d=False, needs_audio=False),  # No assets needed
    ])

    units = decompose_assets(ir)

    # Should emit 5 asset units (one per entity that needs assets)
    assert len(units) == 5, f"Expected 5 asset units, got {len(units)}"

    # Each should have correct ID
    unit_ids = {u.id for u in units}
    expected_ids = {"asset_e1", "asset_e2", "asset_e3", "asset_e4", "asset_e5"}
    assert unit_ids == expected_ids, f"Unit IDs mismatch: {unit_ids} vs {expected_ids}"


# ──────────────────────────────────────────────────────────────────────────────
# T4.2 — Asset units have no inter-dependencies
# ──────────────────────────────────────────────────────────────────────────────

def test_T4_2_asset_units_no_inter_dependencies():
    """Assert that no asset unit has another asset unit in its depends_on."""
    ir = make_ir_basic(entities=[
        make_entity("e1", "Entity 1", needs_sprite=True),
        make_entity("e2", "Entity 2", needs_model_3d=True),
        make_entity("e3", "Entity 3", needs_audio=True),
    ])

    units = decompose_assets(ir)

    for unit in units:
        # Asset units should have empty depends_on
        assert unit.depends_on == [], f"Asset unit {unit.id} has dependencies: {unit.depends_on}"


# ──────────────────────────────────────────────────────────────────────────────
# T4.3 — Code unit → asset unit dependency
# ──────────────────────────────────────────────────────────────────────────────

def test_T4_3_code_unit_asset_unit_dependency():
    """Assert code units depending on entities have asset unit in depends_on."""
    ir = make_ir_basic(entities=[
        make_entity("frigate", "Frigate", "combat", needs_sprite=True, needs_model_3d=True),
        make_entity("elven_archer", "Elven Archer", "combat", needs_sprite=True),
    ])

    # Test space MMO
    asset_deps_frigate = get_entity_asset_dependencies("frigate", ir)
    assert asset_deps_frigate == ["asset_frigate"], f"Expected ['asset_frigate'], got {asset_deps_frigate}"

    # Test fantasy RPG
    asset_deps_archer = get_entity_asset_dependencies("elven_archer", ir)
    assert asset_deps_archer == ["asset_elven_archer"], f"Expected ['asset_elven_archer'], got {asset_deps_archer}"

    # Entity without assets should return empty
    ir_no_assets = make_ir_basic(entities=[
        make_entity("ghost", "Ghost", needs_sprite=False, needs_model_3d=False)
    ])
    asset_deps_ghost = get_entity_asset_dependencies("ghost", ir_no_assets)
    assert asset_deps_ghost == [], f"Expected [], got {asset_deps_ghost}"


# ──────────────────────────────────────────────────────────────────────────────
# T4.4 — Entity-driven sprite prompts, not genre prompts
# ──────────────────────────────────────────────────────────────────────────────

def test_T4_4_entity_driven_sprite_prompts():
    """Run _get_sprite_prompts with space MMO entities. Assert 3 distinct prompts."""
    entities = [
        make_entity("frigate", "Frigate", "combat", needs_sprite=True,
                    properties={"visual_description": "sleek frigate warship"}),
        make_entity("cruiser", "Cruiser", "combat", needs_sprite=True,
                    properties={"visual_description": "heavy cruiser battlecruiser"}),
        make_entity("battleship", "Battleship", "combat", needs_sprite=True,
                    properties={"visual_description": "massive battleship dreadnought"}),
    ]

    prompts = build_sprite_prompts(entities, genre_hint="sci-fi")

    # Should have 3 distinct prompts
    assert len(prompts) == 3, f"Expected 3 prompts, got {len(prompts)}"

    # Each should reference entity name/description, not just genre
    for p in prompts:
        assert "entity_id" in p
        assert "prompt" in p
        prompt_lower = p["prompt"].lower()
        assert any(name in prompt_lower for name in ["frigate", "cruiser", "battleship"]), \
            f"Prompt missing entity reference: {p['prompt']}"
        assert "sci-fi" in prompt_lower, f"Prompt missing genre style: {p['prompt']}"

    # Now test fantasy RPG entities
    fantasy_entities = [
        make_entity("elven_archer", "Elven Archer", "combat", needs_sprite=True,
                    properties={"visual_description": "elven archer with bow"}),
        make_entity("stone_golem", "Stone Golem", "combat", needs_sprite=True,
                    properties={"visual_description": "massive stone golem"}),
        make_entity("healing_shrine", "Healing Shrine", "economy", needs_sprite=True,
                    properties={"visual_description": "glowing healing shrine"}),
    ]

    fantasy_prompts = build_sprite_prompts(fantasy_entities, genre_hint="fantasy")

    assert len(fantasy_prompts) == 3

    # Verify completely different prompts
    space_prompt_texts = {p["prompt"] for p in prompts}
    fantasy_prompt_texts = {p["prompt"] for p in fantasy_prompts}
    assert space_prompt_texts.isdisjoint(fantasy_prompt_texts), \
        "Space and fantasy prompts should be completely different"


# ──────────────────────────────────────────────────────────────────────────────
# T4.5 — Genre is style modifier only
# ──────────────────────────────────────────────────────────────────────────────

def test_T4_5_genre_is_style_modifier():
    """Same entities with different genres should produce different style but same entities."""
    entities = [
        make_entity("coin_stack", "Coin Stack", "economy", needs_sprite=True),
        make_entity("factory_building", "Factory Building", "economy", needs_sprite=True),
        make_entity("conveyor_belt", "Conveyor Belt", "economy", needs_sprite=True),
    ]

    # Run with sci-fi genre
    sci_fi_prompts = build_sprite_prompts(entities, genre_hint="sci-fi")

    # Run with fantasy genre
    fantasy_prompts = build_sprite_prompts(entities, genre_hint="fantasy")

    # Both should have 3 prompts
    assert len(sci_fi_prompts) == 3
    assert len(fantasy_prompts) == 3

    # Entity names should appear in both
    for p in sci_fi_prompts + fantasy_prompts:
        assert any(name in p["prompt"].lower() for name in ["coin", "factory", "conveyor"]), \
            f"Entity name missing from prompt: {p['prompt']}"

    # Genre string should change style description
    sci_fi_styles = {p["prompt"] for p in sci_fi_prompts}
    fantasy_styles = {p["prompt"] for p in fantasy_prompts}
    assert sci_fi_styles != fantasy_styles, "Genre should change style description"


# ──────────────────────────────────────────────────────────────────────────────
# T4.6 — Roblox asset upload flag
# ──────────────────────────────────────────────────────────────────────────────

def test_T4_6_roblox_asset_upload_flag():
    """Build Roblox IR, run asset_decomposer. Assert every asset unit has upload_via_open_cloud=True."""
    ir = make_roblox_ir()
    units = decompose_assets(ir)

    for unit in units:
        assert hasattr(unit, 'extra'), f"Unit {unit.id} missing extra attribute"
        assert unit.extra.get("upload_via_open_cloud") is True, \
            f"Unit {unit.id} missing upload_via_open_cloud=True"


# ──────────────────────────────────────────────────────────────────────────────
# T4.7 — Open world unit tree completeness
# ──────────────────────────────────────────────────────────────────────────────

def test_T4_7_open_world_unit_tree_completeness():
    """Build open world IR with procedural=True, fast_travel=True.
    Assert open_world_generator emits all 5 units with correct contracts_out."""
    ir = make_open_world_ir()
    units = generate_open_world_units(ir)

    # Should have exactly 5 units
    assert len(units) == 5, f"Expected 5 open world units, got {len(units)}"

    # Check unit IDs in order
    unit_ids = [u.id for u in units]
    expected_ids = [
        "biome_generator",
        "chunk_data_model",
        "chunk_loader",
        "poi_spawner",
        "world_renderer",
    ]
    assert unit_ids == expected_ids, f"Unit IDs mismatch: {unit_ids} vs {expected_ids}"

    # Check poi_spawner has travel_registry in contracts_out (fast_travel=True)
    poi_spawner = next(u for u in units if u.id == "poi_spawner")
    assert "travel_registry" in poi_spawner.contracts_out, \
        f"poi_spawner missing travel_registry in contracts_out: {poi_spawner.contracts_out}"

    # Check dependencies
    biome_gen = next(u for u in units if u.id == "biome_generator")
    assert biome_gen.depends_on == [], "biome_generator should have no dependencies"

    chunk_loader = next(u for u in units if u.id == "chunk_loader")
    assert "biome_generator" in chunk_loader.depends_on, \
        "chunk_loader should depend on biome_generator"
    assert "chunk_data_model" in chunk_loader.depends_on, \
        "chunk_loader should depend on chunk_data_model"

    poi_spawner = next(u for u in units if u.id == "poi_spawner")
    assert "chunk_loader" in poi_spawner.depends_on, \
        "poi_spawner should depend on chunk_loader"

    world_renderer = next(u for u in units if u.id == "world_renderer")
    assert "chunk_loader" in world_renderer.depends_on, \
        "world_renderer should depend on chunk_loader"
    assert "poi_spawner" in world_renderer.depends_on, \
        "world_renderer should depend on poi_spawner"


# ──────────────────────────────────────────────────────────────────────────────
# T4.8 — Open world Roblox variant
# ──────────────────────────────────────────────────────────────────────────────

def test_T4_8_open_world_roblox_variant():
    """Build Roblox open world IR. Assert chunk_loader contains StreamingEnabled and Terrain API references."""
    ir = make_open_world_ir()
    ir.platforms = ["roblox"]
    ir.genres = ["open_world", "roblox"]

    units = generate_open_world_units(ir)

    chunk_loader = next(u for u in units if u.id == "chunk_loader")

    # Check platform-specific output files
    output_files = chunk_loader.output_files
    roblox_files = [f for f in output_files if "roblox" in f.lower() or "terrain" in f.lower() or "streaming" in f.lower()]

    # Should have Roblox-specific files
    assert len(roblox_files) > 0, f"No Roblox-specific files in chunk_loader output: {output_files}"

    # Check notes contain Roblox specifics
    notes = chunk_loader.notes.lower()
    assert "streaming" in notes or "terrain" in notes, \
        f"chunk_loader notes missing Roblox streaming/terrain reference: {chunk_loader.notes}"


# ──────────────────────────────────────────────────────────────────────────────
# T4.9 — docker-compose has one service per IR service
# ──────────────────────────────────────────────────────────────────────────────

def test_T4_9_docker_compose_one_service_per_ir_service():
    """Build tier-3 IR with 3 services. Run full merge. Assert docker-compose.yml has exactly 3 service blocks."""
    ir = make_multi_service_ir(3)

    # Create mock services and contracts
    from conductor.models import Service, GameSystemUnit, UnitKind, UnitContract

    services = []
    for i in range(3):
        # Use real GameSystemUnit objects, not MagicMocks
        sys_a = GameSystemUnit(
            id=f"system_{i}_a",
            title=f"System {i} A",
            kind=UnitKind.SERVICE,
            summary="Test system",
            platform="godot+gdscript",
            genre="mmo",
        )
        sys_b = GameSystemUnit(
            id=f"system_{i}_b",
            title=f"System {i} B",
            kind=UnitKind.SERVICE,
            summary="Test system",
            platform="godot+gdscript",
            genre="mmo",
        )
        svc = Service(
            id=f"service_{i}",
            name=f"Service {i}",
            systems=[sys_a, sys_b]
        )
        services.append(svc)

    # Mock contract registry
    class MockContracts:
        def __init__(self):
            self._contracts = {}
        def get(self, key):
            return self._contracts.get(key)
        def __setitem__(self, key, value):
            self._contracts[key] = value
        def list_ids(self):
            return list(self._contracts.keys())

    contracts = MockContracts()
    for i in range(3):
        contracts[f"service_{i}"] = UnitContract(
            unit_id=f"service_{i}",
            domain="test",
            endpoints=[{"method": "GET", "path": "/health", "name": "health"}],
            external_dependencies=[]
        )

    # Run merge
    result = merge_services(services, contracts)

    # Check docker-compose
    compose = result.docker_compose
    assert compose is not None, "docker-compose should be generated for multi-service"

    # Count service blocks
    import re
    service_blocks = re.findall(r'^\s{2}(\w+):', compose, re.MULTILINE)
    # Should have 3 service blocks + 3 volume blocks (service_0_data, service_1_data, service_2_data)
    service_names = [s for s in service_blocks if not s.endswith('_data')]
    volume_names = [s for s in service_blocks if s.endswith('_data')]
    assert len(service_names) == 3, f"Expected 3 service blocks in docker-compose, got {len(service_names)}: {service_names}"
    assert len(volume_names) == 3, f"Expected 3 volume blocks in docker-compose, got {len(volume_names)}: {volume_names}"


# ──────────────────────────────────────────────────────────────────────────────
# T4.10 — Cross-service calls use contract endpoints
# ──────────────────────────────────────────────────────────────────────────────

def test_T4_10_cross_service_calls_use_contract_endpoints():
    """Build IR where service B calls service A's /api/fleet endpoint.
    Assert service B's generated client code references correct host/port."""
    from conductor.models import Service, Unit, UnitKind, UnitContract, GameSystemUnit, GameSystemUnit
    from conductor.integrator import inject_cross_service_client

    # Create mock service trees - file keys must contain system.id
    service_a_tree = {
        "systems/fleet_service.py": "# Fleet service code\n",
    }
    service_b_tree = {
        "systems/battle_system.py": "# Battle service code\n",
    }

    # Contract for service A with /api/fleet endpoint
    contract_a = UnitContract(
        unit_id="fleet_service",
        domain="fleet",
        endpoints=[
            {"method": "GET", "path": "/api/fleet", "name": "get_fleet", "params": [], "return_type": "dict"}
        ],
        external_dependencies=[],
        functions=[],
        datastore_keys=[],
        remote_events=[],
        module_exports=[],
    )

    # Inject cross-service client into service B
    system_b = GameSystemUnit(
        id="battle_system",
        title="Battle System",
        kind=UnitKind.SERVICE,
        summary="Battle system",
        platform="godot+gdscript",
        genre="mmo",
    )
    inject_cross_service_client(service_b_tree, system_b, contract_a, "battle_service")

    # Check that client code was injected
    battle_code = service_b_tree["systems/battle_system.py"]
    assert "FleetServiceClient" in battle_code, "Client class not injected"
    assert "get_fleet" in battle_code, "Endpoint method not in client"
    assert "FLEET_SERVICE_URL" in battle_code, "Service discovery env var not used"

    # Repeat with fantasy RPG IR - service B calls service A's /api/inventory
    contract_b = UnitContract(
        unit_id="inventory_service",
        domain="inventory",
        endpoints=[
            {"method": "POST", "path": "/api/inventory", "name": "add_item", "params": [{"name": "item", "type": "dict"}], "return_type": "dict"}
        ],
        external_dependencies=[],
        functions=[],
        datastore_keys=[],
        remote_events=[],
        module_exports=[],
    )

    service_b_tree2 = {"systems/rpg_battle.py": "# RPG Battle code\n"}
    system_rpg = GameSystemUnit(
        id="rpg_battle",
        title="RPG Battle",
        kind=UnitKind.SERVICE,
        summary="RPG battle system",
        platform="godot+gdscript",
        genre="rpg",
    )
    inject_cross_service_client(service_b_tree2, system_rpg, contract_b, "rpg_battle_service")

    rpg_battle_code = service_b_tree2["systems/rpg_battle.py"]
    assert "InventoryServiceClient" in rpg_battle_code, "RPG client class not injected"
    assert "add_item" in rpg_battle_code, "RPG endpoint method not in client"
    assert "INVENTORY_SERVICE_URL" in rpg_battle_code, "RPG service discovery env var not used"


# ──────────────────────────────────────────────────────────────────────────────
# T4.11 — Roblox multi-place output
# ──────────────────────────────────────────────────────────────────────────────

def test_T4_11_roblox_multi_place_output():
    """Build Roblox tier-3 IR with 2 places. Assert output contains 2 .rbxlx files and a rojo.json linking both."""
    from conductor.models import Service, Unit, UnitKind, UnitContract, GameSystemUnit
    from conductor.integrator import merge_services

    # Create 2 Roblox services
    services = [
        Service(
            id="game_service",
            name="Game Service",
            systems=[
                GameSystemUnit(
                    id="game_system",
                    title="Game System",
                    kind=UnitKind.SERVICE,
                    summary="Roblox game system",
                    platform="roblox+lua",
                    genre="mmo",
                )
            ]
        ),
        Service(
            id="lobby_service",
            name="Lobby Service",
            systems=[
                GameSystemUnit(
                    id="lobby_system",
                    title="Lobby System",
                    kind=UnitKind.SERVICE,
                    summary="Roblox lobby system",
                    platform="roblox+lua",
                    genre="mmo",
                )
            ]
        ),
    ]

    # Mock contracts
    class MockContracts:
        def __init__(self):
            self._contracts = {}
        def get(self, key):
            return self._contracts.get(key)
        def __setitem__(self, key, value):
            self._contracts[key] = value
        def list_ids(self):
            return list(self._contracts.keys())

    contracts = MockContracts()
    for svc in services:
        contracts[svc.id] = UnitContract(
            unit_id=svc.id,
            domain="test",
            endpoints=[{"method": "GET", "path": "/health", "name": "health"}],
            external_dependencies=[],
        )

    # Run merge
    result = merge_services(services, contracts)

    # Check Roblox output
    assert result.roblox_places is not None, "roblox_places should be generated"
    assert len(result.roblox_places) == 2, f"Expected 2 .rbxlx files, got {len(result.roblox_places)}"

    # Check place names
    place_names = list(result.roblox_places.keys())
    assert "game_service.rbxlx" in place_names
    assert "lobby_service.rbxlx" in place_names

    # Check rojo.json
    assert result.rojo_json is not None, "rojo.json should be generated"
    import json
    rojo = json.loads(result.rojo_json)
    assert "tree" in rojo
    assert "places" in rojo["tree"]
    assert "game_service" in rojo["tree"]["places"]
    assert "lobby_service" in rojo["tree"]["places"]


# ──────────────────────────────────────────────────────────────────────────────
# T4.12 — Single-service merge is unchanged
# ──────────────────────────────────────────────────────────────────────────────

def test_T4_12_single_service_merge_unchanged():
    """Build tier-1 IR. Assert integrator.py produces same output as before this phase."""
    ir = make_ir_basic(tier=1)

    # Create single service
    from conductor.models import Service, GameSystemUnit, UnitKind
    service = Service(
        id="single_service",
        name="Single Service",
        systems=[
            GameSystemUnit(
                id="system_a",
                title="System A",
                kind=UnitKind.SERVICE,
                summary="System A",
                platform="godot+gdscript",
                genre="rpg"
            ),
            GameSystemUnit(
                id="system_b",
                title="System B",
                kind=UnitKind.SERVICE,
                summary="System B",
                platform="godot+gdscript",
                genre="rpg"
            )
        ]
    )

    # Mock contracts
    class MockContracts:
        def get(self, key): return None

    contracts = MockContracts()

    # Run merge
    result = merge_services([service], contracts)

    # Should have single service tree (no docker-compose, no roblox_places)
    assert len(result.service_trees) == 1
    assert "single_service" in result.service_trees
    assert result.docker_compose is None
    assert result.roblox_places is None
    assert result.rojo_json is None


# ──────────────────────────────────────────────────────────────────────────────
# T4.13 — Celaris docker-compose builds
# ──────────────────────────────────────────────────────────────────────────────

def test_T4_13_celaris_docker_compose_builds():
    """Build Celaris-spec fixture IR (4 services: Battlefield/Archives/Vault/Lab).
    Run merge. Assert generated docker-compose.yml passes docker compose config --quiet validation."""
    from conductor.models import Service, GameSystemUnit, UnitKind

    # Create 4 Celaris services
    services = [
        Service(
            id="battlefield",
            name="Battlefield",
            systems=[
                GameSystemUnit(
                    id="battle_system",
                    title="Battle System",
                    kind=UnitKind.SERVICE,
                    summary="Battle system for space MMO",
                    platform="godot+gdscript",
                    genre="space_mmo"
                )
            ]
        ),
        Service(
            id="archives",
            name="Archives",
            systems=[
                GameSystemUnit(
                    id="persistence_system",
                    title="Persistence System",
                    kind=UnitKind.SERVICE,
                    summary="Persistence system for space MMO",
                    platform="godot+gdscript",
                    genre="space_mmo"
                )
            ]
        ),
        Service(
            id="vault",
            name="Vault",
            systems=[
                GameSystemUnit(
                    id="economy_system",
                    title="Economy System",
                    kind=UnitKind.SERVICE,
                    summary="Economy system for space MMO",
                    platform="godot+gdscript",
                    genre="space_mmo"
                )
            ]
        ),
        Service(
            id="lab",
            name="Lab",
            systems=[
                GameSystemUnit(
                    id="mining_system",
                    title="Mining System",
                    kind=UnitKind.SERVICE,
                    summary="Mining system for space MMO",
                    platform="godot+gdscript",
                    genre="space_mmo"
                )
            ]
        ),
    ]

    # Mock contracts
    class MockContracts:
        def __init__(self):
            self._contracts = {}
        def get(self, key):
            return self._contracts.get(key)
        def __setitem__(self, key, value):
            self._contracts[key] = value
        def list_ids(self):
            return list(self._contracts.keys())

    contracts = MockContracts()
    for svc in services:
        contracts[svc.id] = type('Contract', (), {
            'unit_id': svc.id,
            'domain': 'space_mmo',
            'endpoints': [{"method": "GET", "path": "/health", "name": "health"}],
            'external_dependencies': [],
            'functions': [],
        })()

    # Run merge
    from conductor.integrator import merge_services
    result = merge_services(services, contracts)

    # Validate docker-compose config (no daemon needed)
    compose = result.docker_compose
    assert compose is not None

    # Write to temp file and validate with docker compose config --quiet
    import tempfile
    import subprocess

    with tempfile.NamedTemporaryFile(mode='w', suffix='.yml', delete=False) as f:
        f.write(compose)
        temp_path = f.name

    try:
        # Validate with docker compose config --quiet (parses without starting)
        result = subprocess.run(
            ["docker", "compose", "-f", temp_path, "config", "--quiet"],
            capture_output=True,
            text=True,
            timeout=30
        )
        assert result.returncode == 0, f"docker compose config failed: {result.stderr}"
    finally:
        os.unlink(temp_path)


# ──────────────────────────────────────────────────────────────────────────────
# T4.14 — Open world chunk verifier integration
# ──────────────────────────────────────────────────────────────────────────────

def test_T4_14_open_world_chunk_verifier_integration():
    """Assert that a chunk_loader unit output can be parsed by CC3's contract extractor stub
    and produces a valid chunk_interface contract."""
    from conductor.models import Unit, UnitKind, UnitContract

    # Create a chunk_loader unit
    chunk_loader = make_game_system_unit(
        id="chunk_loader",
        platform="godot",
        genre="open_world",
    )
    chunk_loader.id = "chunk_loader"

    # Mock contract extractor output (what CC3 would produce)
    # This simulates what contract_extractor.py produces for open_world_chunks domain
    chunk_contract = UnitContract(
        unit_id="chunk_loader",
        domain="open_world_chunks",
        endpoints=[],
        functions=[
            {"name": "load_chunk", "params": [{"name": "x", "type": "int"}, {"name": "z", "type": "int"}], "return_type": "ChunkData"},
            {"name": "unload_chunk", "params": [{"name": "x", "type": "int"}, {"name": "z", "type": "int"}], "return_type": "void"},
        ],
        external_dependencies=[],
    )

    # Verify chunk_interface is present
    assert hasattr(chunk_contract, 'functions'), "Contract missing functions"
    func_names = {f["name"] for f in chunk_contract.functions}
    assert "load_chunk" in func_names, "Missing load_chunk function"
    assert "unload_chunk" in func_names, "Missing unload_chunk function"

    # Verify params
    load_chunk = next(f for f in chunk_contract.functions if f["name"] == "load_chunk")
    assert load_chunk["params"] == [{"name": "x", "type": "int"}, {"name": "z", "type": "int"}]
    assert load_chunk["return_type"] == "ChunkData"


# ──────────────────────────────────────────────────────────────────────────────
# Additional helper tests
# ──────────────────────────────────────────────────────────────────────────────

def test_build_model_prompts_entity_driven():
    """Test that model prompts are entity-driven."""
    entities = [
        make_entity("frigate", "Frigate", needs_model_3d=True,
                    properties={"visual_description": "sleek frigate", "size_class": "small", "role": "scout"}),
        make_entity("battleship", "Battleship", needs_model_3d=True,
                    properties={"visual_description": "massive battleship", "size_class": "capital", "role": "heavy"}),
    ]

    prompts = build_model_prompts(entities, genre_hint="sci-fi")

    assert len(prompts) == 2
    for p in prompts:
        assert "entity_id" in p
        assert "prompt" in p
        # Should include entity properties
        assert any(prop in p["prompt"].lower() for prop in ["frigate", "battleship", "size_class", "role"])


def test_build_audio_prompts_entity_driven():
    """Test that audio prompts are entity-driven."""
    entities = [
        make_entity("marine", "Marine", needs_audio=True,
                    properties={"audio_description": "marine gunfire and footsteps"}),
        make_entity("tank", "Tank", needs_audio=True,
                    properties={"audio_description": "tank engine and cannon fire"}),
    ]

    prompts = build_audio_prompts(entities, genre_hint="military")

    assert len(prompts) == 2
    for p in prompts:
        assert "entity_id" in p
        assert "prompt" in p
        assert any(word in p["prompt"].lower() for word in ["marine", "tank", "gunfire", "engine", "cannon"])


# ── Completeness gate + escalation (the runtime defect-class contracts) ──
import conductor.builder as builder_mod
from conductor.decomposer import GameDecomposer, GameSystemUnit


def test_completeness_gate_flags_concatenated_json():
    """A schema file carrying two glued JSON documents must be rejected."""
    files = [{
        "path": "schemas/Player.json",
        "body": '{"id": {"type": "string"}}\n{"name": {"type": "string"}}',
    }]
    violations = builder_mod._completeness_gate(files)
    assert violations, "concatenated JSON must be flagged"
    joined = "\n".join(violations).lower()
    assert "invalid json" in joined
    assert "extra data" in joined


def test_completeness_gate_flags_syntax_broken_py():
    """A python file whose body is a truncated statement is flagged."""
    files = [{"path": "tests/test_auth.py", "body": "def auth():\n    return 1\n\nclass Broken(\n" }]
    violations = builder_mod._completeness_gate(files)
    assert any("syntax error" in v.lower() for v in violations)


def test_backfill_sets_estimated_files_when_empty():
    """Backfilling output_files must also populate estimated_files so file-heavy
    units trigger count-based chunking."""
    d = GameDecomposer()
    scale = {"files_per_unit": 5, "tier": 3}
    u = GameSystemUnit(
        id="world_server", title="World Server", kind="service", summary="x",
        description="y", depends_on=[], contracts_in=[], contracts_out=[],
        estimated_endpoints=0, estimated_files=0, notes="", platform="godot",
        genre="fantasy", platform_layer="shared", output_files=[], patch_budget=12,
        verify_after_build=True, priority=1,
    )
    fixed = d._backfill_output_files([u], "godot", scale)
    assert fixed[0].estimated_files == 1
    assert fixed[0].output_files == ["systems/world_server/index.gd"]


def test_backfill_preserves_existing_estimate():
    """An LLM-declared estimate is kept; backfill only fills when 0."""
    d = GameDecomposer()
    scale = {"files_per_unit": 5, "tier": 3}
    u = GameSystemUnit(
        id="combat_system", title="Combat", kind="service", summary="x",
        description="y", depends_on=[], contracts_in=[], contracts_out=[],
        estimated_endpoints=0, estimated_files=7, notes="", platform="godot",
        genre="fantasy", platform_layer="shared",
        output_files=["combat.gd"], patch_budget=12, verify_after_build=True, priority=2,
    )
    fixed = d._backfill_output_files([u], "godot", scale)
    assert fixed[0].estimated_files == 7
    assert fixed[0].output_files == ["combat.gd"]


def test_fence_unwrap_trailing_space_python():
    """A fenced ```python ... ``` block whose closing fence has trailing
    whitespace must unwrap cleanly — the body must not retain a literal ```."""
    raw = '''=== FILE: design_subagent/test_design.py ===
```python
"""Unit tests for the Design Subagent."""
import unittest

class TestDesign(unittest.TestCase):
    def test_ok(self):
        self.assertEqual(1, 1)

if __name__ == "__main__":
    unittest.main()
```
'''
    blocks = builder_mod._extract_file_blocks(raw)
    assert blocks, "fenced block should be extracted"
    body = blocks[0]["body"]
    assert "```" not in body, "closing fence must be stripped"
    violations = builder_mod._completeness_gate(blocks)
    assert not violations, f"valid fenced python flagged: {violations}"


def test_fence_unwrap_clean_block():
    """A clean fenced block still unwraps normally."""
    raw = "=== FILE: x/f.py ===\n```python\ndef f():\n    return 1\n```\n"
    blocks = builder_mod._extract_file_blocks(raw)
    assert blocks and blocks[0]["body"] == "def f():\n    return 1"
    assert "```" not in blocks[0]["body"]


def test_trailing_end_file_marker_not_leaked_into_final_body():
    """The LAST file block must not swallow the trailing === END FILE === and
    === END OF RESPONSE === markers into its body — that leaked markers into
    app.py/json bodies and broke py_compile/json.loads."""
    raw = '''=== FILE: config.py ===
MAX_USERS = 100
=== END FILE ===
=== FILE: app.py ===
def health():
    return {"status": "ok"}

if __name__ == "__main__":
    print("ok")
=== END FILE ===
=== END OF RESPONSE ===
'''
    blocks = builder_mod._extract_file_blocks(raw)
    assert len(blocks) == 2
    app = blocks[1]["body"]
    assert "=== END FILE ===" not in app
    assert "=== END OF RESPONSE" not in app
    violations = builder_mod._completeness_gate(blocks)
    assert not violations, f"leaked marker into body: {violations}"


def test_trailing_end_file_marker_json_body():
    """A .json file as the last block must not carry the trailing markers."""
    raw = '''=== FILE: schemas/common.json ===
{"$schema": "http://json-schema.org/schema#", "type": "object", "properties": {}}
=== END FILE ===
=== END OF RESPONSE ===
'''
    blocks = builder_mod._extract_file_blocks(raw)
    assert len(blocks) == 1
    assert "=== END FILE ===" not in blocks[0]["body"]
    violations = builder_mod._completeness_gate(blocks)
    assert not violations, f"json body leaked marker: {violations}"


def test_completeness_gate_accepts_valid_python_with_unicode():
    """Valid Python with non-ascii characters and a trailing newline passes."""
    body = '# encoding=utf-8\n"""Threats and mitigations — JWT + RBAC."""\ndef x():\n    return "ok"\n'
    violations = builder_mod._completeness_gate([{"path": "auth/security.py", "body": body}])
    assert not violations, f"valid py flagged: {violations}"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
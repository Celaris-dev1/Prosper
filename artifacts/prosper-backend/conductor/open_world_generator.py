"""
Open World Generator — CC4 Phase 1.5 / Phase 5
==============================================
Generates the unit tree for open world games when ir.open_world is not None.
Produces 5 core units in dependency order.
"""
from __future__ import annotations
from typing import List, Optional
from conductor.models import Unit, UnitKind
from conductor.game_spec_ir import GameSpecIR, OpenWorldIR


def generate_open_world_units(ir: GameSpecIR) -> List[Unit]:
    """
    Activated when ir.open_world is not None.
    Generates the following unit tree:

    biome_generator          ← noise params from ir.open_world
        └── chunk_data_model ← defines ChunkData shape (contract output)
            └── chunk_loader ← streams/unloads chunks, LOD levels from ir.open_world.lod_levels
                └── poi_spawner  ← spawns POIs per ir.open_world.poi_types
                    └── world_renderer ← ties into engine's scene system

    Returns units in dependency order (dependencies first).
    """
    if ir.open_world is None:
        return []

    ow: OpenWorldIR = ir.open_world
    primary_platform = ir.platforms[0] if ir.platforms else "generic"
    is_roblox = primary_platform == "roblox"
    is_godot = primary_platform.startswith("godot")
    is_phaser = primary_platform.startswith("phaser")

    units = []

    # 1. Biome Generator - produces biome noise/config
    biome_generator = Unit(
        id="biome_generator",
        title="Biome Generator",
        kind=UnitKind.SERVICE,
        summary=f"Procedural biome generation using seeded noise. Biomes: {', '.join(ow.biomes)}",
        deliverables=["biome_noise_config", "biome_transition_rules"],
        depends_on=[],
        contracts_out=["biome_config"],
        contracts_in=[],
        estimated_endpoints=0,
        estimated_files=3,
        notes=f"Map size: {ow.map_size_km}km | Chunk size: {ow.chunk_size_m}m | Procedural: {ow.procedural}",
        platform=primary_platform,
        genre=ir.genres[0] if ir.genres else "open_world",
        platform_layer="shared",
        output_files=[
            "systems/biome_generator.py",
            "config/biome_noise.json",
            "config/biome_transitions.json",
        ],
        patch_budget=4,
        verify_after_build=True,
        priority=20,
    )
    units.append(biome_generator)

    # 2. Chunk Data Model - defines the ChunkData contract shape
    chunk_data_model = Unit(
        id="chunk_data_model",
        title="Chunk Data Model",
        kind=UnitKind.CONTRACTS,
        summary="Defines ChunkData schema: terrain, entities, POIs, LOD levels. Contract for chunk_loader and poi_spawner.",
        deliverables=["ChunkData schema", "ChunkLoadRequest/Response types"],
        depends_on=["biome_generator"],
        contracts_out=["chunk_interface"],
        contracts_in=["biome_config"],
        estimated_endpoints=0,
        estimated_files=2,
        notes=f"Chunk size: {ow.chunk_size_m}m | LOD levels: {getattr(ow, 'lod_levels', 3)}",
        platform=primary_platform,
        genre=ir.genres[0] if ir.genres else "open_world",
        platform_layer="shared",
        output_files=[
            "contracts/chunk_data.py",
            "contracts/chunk_interface.py",
        ],
        patch_budget=2,
        verify_after_build=True,
        priority=25,
    )
    units.append(chunk_data_model)

    # 3. Chunk Loader - streams/unloads chunks, handles LOD
    chunk_loader = Unit(
        id="chunk_loader",
        title="Chunk Loader / Streaming System",
        kind=UnitKind.SERVICE,
        summary=f"Streams chunks within 3-chunk radius of player. LOD: full@1, medium@2, billboard@3. Fast travel: {ow.fast_travel}",
        deliverables=["load_chunk(x,z)", "unload_chunk(x,z)", "get_chunk_data(x,z)", "streaming_manager"],
        depends_on=["biome_generator", "chunk_data_model"],
        contracts_out=["chunk_streaming"],
        contracts_in=["biome_config", "chunk_interface"],
        estimated_endpoints=4,
        estimated_files=5,
        notes=f"Stream radius: 3 chunks | Chunk size: {ow.chunk_size_m}m | Procedural: {ow.procedural} | StreamingEnabled: true | Terrain API",
        platform=primary_platform,
        genre=ir.genres[0] if ir.genres else "open_world",
        platform_layer="client" if not is_roblox else "shared",
        output_files=[
            "systems/chunk_loader.py",
            "systems/streaming_manager.py",
            "systems/lod_controller.py",
            "contracts/chunk_streaming.py",
        ] + (["systems/roblox_terrain_streaming.luau"] if is_roblox else []) + (["systems/godot_multimesh_streaming.gd"] if is_godot else []),
        patch_budget=6,
        verify_after_build=True,
        priority=30,
    )
    units.append(chunk_loader)

    # 4. POI Spawner - spawns POIs per poi_types
    poi_spawner = Unit(
        id="poi_spawner",
        title="POI Spawner",
        kind=UnitKind.SERVICE,
        summary=f"Spawns points of interest: {', '.join(ow.poi_types)}. Density and respawn rules from biome_gen domain config.",
        deliverables=["spawn_poi(chunk_x, chunk_z)", "poi_registry", "respawn_manager"],
        depends_on=["chunk_loader", "biome_generator"],
        contracts_out=["poi_registry", "travel_registry"] if ow.fast_travel else ["poi_registry"],
        contracts_in=["chunk_interface", "biome_config"],
        estimated_endpoints=3,
        estimated_files=4,
        notes=f"POI types: {', '.join(ow.poi_types)} | Fast travel: {ow.fast_travel}",
        platform=primary_platform,
        genre=ir.genres[0] if ir.genres else "open_world",
        platform_layer="server" if not is_roblox else "shared",
        output_files=[
            "systems/poi_spawner.py",
            "systems/poi_registry.py",
            "systems/respawn_manager.py",
        ] + (["contracts/travel_registry.py"] if ow.fast_travel else []),
        patch_budget=6,
        verify_after_build=True,
        priority=35,
    )
    units.append(poi_spawner)

    # 5. World Renderer - ties into engine's scene system
    world_renderer = Unit(
        id="world_renderer",
        title="World Renderer Integration",
        kind=UnitKind.FRONTEND,
        summary=f"Engine-specific world rendering: {primary_platform} scene integration, biome transitions, LOD switching",
        deliverables=["scene_setup", "biome_transition_shader", "lod_switching"],
        depends_on=["chunk_loader", "poi_spawner"],
        contracts_out=["world_render_interface"],
        contracts_in=["chunk_streaming", "poi_registry"],
        estimated_endpoints=0,
        estimated_files=4,
        notes=f"Platform: {primary_platform} | Biomes: {', '.join(ow.biomes)}",
        platform=primary_platform,
        genre=ir.genres[0] if ir.genres else "open_world",
        platform_layer="client",
        output_files=_get_renderer_output_files(primary_platform, ow),
        patch_budget=8,
        verify_after_build=True,
        priority=40,
    )
    units.append(world_renderer)

    return units


def _get_renderer_output_files(platform: str, ow: OpenWorldIR) -> List[str]:
    """Platform-specific output files for world renderer."""
    base = [
        "systems/world_renderer.py",
        "shaders/biome_transition.glsl",
        "systems/lod_switcher.py",
    ]

    if platform == "roblox":
        return base + [
            "client/WorldRenderer.client.luau",
            "shared/TerrainBiomeConfig.luau",
            "shared/LODConfig.luau",
        ]
    elif platform.startswith("godot"):
        return base + [
            "scenes/WorldRenderer.tscn",
            "scripts/WorldRenderer.gd",
            "scripts/BiomeTransitionMaterial.gdshader",
            "scripts/MultiMeshVegetation.gd",
        ]
    elif platform.startswith("phaser"):
        return base + [
            "src/systems/WorldRenderer.ts",
            "src/systems/ChunkTilemapLoader.ts",
            "src/shaders/BiomeTransition.glsl",
        ]
    elif platform.startswith("pygame"):
        return base + [
            "systems/world_renderer.py",
            "systems/chunk_surface_cache.py",
        ]
    elif platform.startswith("unity"):
        return base + [
            "Assets/Scripts/World/WorldRenderer.cs",
            "Assets/Shaders/BiomeTransition.shader",
            "Assets/Scripts/World/LODSwitcher.cs",
        ]

    return base


def inject_open_world_builder_context(ir: GameSpecIR, unit: Unit) -> dict:
    """
    Inject open world specific context into builder prompt for open_world units.
    Called from builder.py when building open_world domain units.
    """
    if ir.open_world is None:
        return {}

    ow: OpenWorldIR = ir.open_world
    primary_platform = ir.platforms[0] if ir.platforms else "generic"

    context = {
        "open_world": {
            "map_size_km": ow.map_size_km,
            "chunk_size_m": ow.chunk_size_m,
            "biomes": ow.biomes,
            "poi_types": ow.poi_types,
            "procedural": ow.procedural,
            "fast_travel": ow.fast_travel,
            "lod_levels": getattr(ow, 'lod_levels', 3),
            "streaming_radius_chunks": 3,
        },
        "platform_specific": {},
    }

    # Platform-specific hints for the LLM builder
    if primary_platform == "roblox":
        context["platform_specific"] = {
            "engine": "Roblox Luau",
            "streaming": "Workspace.StreamingEnabled = true",
            "terrain": "Terrain API for biomes (ReadVoxels/WriteVoxels)",
            "poi": "Parts/Models in Workspace with CollectionService tags",
            "lod": "Model.LevelOfDetail = Enum.ModelLevelOfDetail.StreamingMesh",
            "fast_travel": "TeleportService + MemoryStoreService for cross-place",
        }
    elif primary_platform.startswith("godot"):
        context["platform_specific"] = {
            "engine": "Godot 4 GDScript",
            "streaming": "MultiMeshInstance3D for vegetation, NavigationServer3D for pathfinding",
            "terrain": "HeightMapShape3D + ShaderMaterial for biome blending",
            "poi": "Node3D scenes instantiated via PackedScene",
            "lod": "GeometryInstance3D.lod_bias + VisibilityNotifier3D",
            "fast_travel": "SceneTree.change_scene_to_file() or Node3D global_position",
        }
    elif primary_platform.startswith("phaser"):
        context["platform_specific"] = {
            "engine": "Phaser 3 TypeScript",
            "streaming": "Phaser.Loader.LoaderPlugin for on-demand chunk assets",
            "terrain": "Tilemap chunks loaded asynchronously",
            "poi": "GameObjects with custom data, object pooling",
            "lod": "Render texture scaling + sprite LOD",
            "fast_travel": "Scene transition with cached chunk data",
        }

    return context
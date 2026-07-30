"""
L4 Open World Verifier — CC3 Phase 4 / CC4 Integration
=======================================================
Autonomous playtest for open world games:
- Walk player across chunk boundary, assert chunk load/unload fires
- Discover one POI per poi_type in ir.open_world.poi_types
- Traverse two biome transitions
- Assert no frame-rate drop below threshold during streaming
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import List, Dict, Any, Optional
import asyncio
import time


@dataclass
class PlaytestStep:
    name: str
    action: str
    params: Dict[str, Any]
    expected: Dict[str, Any]
    timeout: float = 15.0


@dataclass
class PlaytestResult:
    passed: bool
    steps_completed: int
    steps_total: int
    errors: List[str]
    metrics: Dict[str, Any]


async def run_open_world_playtest(
    build_output: str,
    open_world_ir: Any,
    platform: str
) -> PlaytestResult:
    """
    Main entry point for L4 Open World verification.
    Called by CC3's verifier runner with build output path and IR.
    Returns PlaytestResult with pass/fail and metrics.
    """
    errors = []
    steps_completed = 0
    metrics = {
        "chunk_loads": 0,
        "chunk_unloads": 0,
        "pois_discovered": [],
        "biome_transitions": 0,
        "min_fps": 999,
        "avg_fps": 0,
        "frame_times": [],
    }

    try:
        # Connect to running game
        client = await connect_to_game(build_output, platform)

        # Build test steps from IR
        steps = build_open_world_test_steps(open_world_ir, platform)

        for step in steps:
            try:
                result = await execute_step(client, step, metrics, open_world_ir)
                steps_completed += 1

                if not result.get("success", False):
                    errors.append(f"Step '{step.name}' failed: {result.get('error', 'unknown')}")
                    if step.expected.get("required", True):
                        break  # Required step failed

            except Exception as e:
                errors.append(f"Step '{step.name}' exception: {e}")
                if step.expected.get("required", True):
                    break

        # Final metrics check
        metrics["avg_fps"] = sum(metrics["frame_times"]) / len(metrics["frame_times"]) if metrics["frame_times"] else 0
        min_fps = metrics["min_fps"]

        # Assertions
        if min_fps < 30:  # Threshold
            errors.append(f"Frame rate dropped below 30 FPS (min: {min_fps:.1f})")

        if metrics["chunk_loads"] == 0:
            errors.append("No chunk loads detected during playtest")

        expected_poi_types = set(open_world_ir.poi_types)
        discovered_poi_types = set(metrics["pois_discovered"])
        if not expected_poi_types.issubset(discovered_poi_types):
            missing = expected_poi_types - discovered_poi_types
            errors.append(f"Missing POI types: {missing}")

        if metrics["biome_transitions"] < 2:
            errors.append(f"Only {metrics['biome_transitions']} biome transitions (need >= 2)")

        passed = len(errors) == 0

    except Exception as e:
        errors.append(f"Playtest crashed: {e}")
        passed = False
    finally:
        try:
            await client.disconnect()
        except Exception:
            pass

    return PlaytestResult(
        passed=passed,
        steps_completed=steps_completed,
        steps_total=len(steps) if 'steps' in locals() else 0,
        errors=errors,
        metrics=metrics,
    )


def build_open_world_test_steps(open_world_ir: Any, platform: str) -> List[PlaytestStep]:
    """Build test steps from open world IR."""
    steps = []

    # Step 1: Launch and wait for initial chunk load
    steps.append(PlaytestStep(
        name="initial_load",
        action="wait_for_state",
        params={"state": "chunk_loaded", "chunk": [0, 0]},
        expected={"chunk_loaded": True, "required": True},
        timeout=30.0
    ))

    # Step 2: Move player to chunk boundary (trigger streaming)
    steps.append(PlaytestStep(
        name="cross_chunk_boundary",
        action="move_player",
        params={
            "start": [0, 0, 0],
            "target": [open_world_ir.chunk_size_m * 1.5, 0, 0],  # Cross into next chunk
            "speed": 10.0
        },
        expected={
            "chunk_load_fired": True,
            "chunk_unload_fired": True,
            "new_chunk": [1, 0],
            "required": True
        },
        timeout=20.0
    ))

    # Step 3: Discover POIs - one per type
    for poi_type in open_world_ir.poi_types:
        steps.append(PlaytestStep(
            name=f"discover_poi_{poi_type}",
            action="find_poi",
            params={"poi_type": poi_type, "search_radius": open_world_ir.chunk_size_m * 3},
            expected={"poi_found": True, "poi_type": poi_type, "required": True},
            timeout=30.0
        ))

    # Step 4: Cross biome boundaries (need at least 2 transitions)
    biome_count = len(open_world_ir.biomes)
    if biome_count >= 2:
        # Move from biome 0 to biome 1
        steps.append(PlaytestStep(
            name="biome_transition_0_to_1",
            action="move_player",
            params={
                "start": [0, 0, 0],
                "target": [open_world_ir.chunk_size_m * 5, 0, 0],  # Far enough for biome change
                "speed": 15.0
            },
            expected={"biome_changed": True, "from_biome": open_world_ir.biomes[0], "to_biome": open_world_ir.biomes[1], "required": True},
            timeout=25.0
        ))

        # Move to biome 2 (or back to 0 if only 2 biomes)
        if biome_count >= 3:
            target_biome = open_world_ir.biomes[2]
        else:
            target_biome = open_world_ir.biomes[0]

        steps.append(PlaytestStep(
            name="biome_transition_1_to_2",
            action="move_player",
            params={
                "start": [open_world_ir.chunk_size_m * 5, 0, 0],
                "target": [open_world_ir.chunk_size_m * 10, 0, 0],
                "speed": 15.0
            },
            expected={"biome_changed": True, "from_biome": open_world_ir.biomes[1], "to_biome": target_biome, "required": True},
            timeout=25.0
        ))

    # Step 5: Fast travel test (if enabled)
    if open_world_ir.fast_travel:
        steps.append(PlaytestStep(
            name="fast_travel",
            action="fast_travel",
            params={"destination_poi": open_world_ir.poi_types[0] if open_world_ir.poi_types else "origin"},
            expected={"teleported": True, "chunk_streamed": True, "required": False},
            timeout=15.0
        ))

    # Step 6: Stress test - rapid movement across chunks
    steps.append(PlaytestStep(
        name="stress_streaming",
        action="move_player",
        params={
            "start": [0, 0, 0],
            "target": [open_world_ir.chunk_size_m * 8, 0, open_world_ir.chunk_size_m * 8],
            "speed": 30.0  # Fast movement
        },
        expected={
            "chunks_streamed": True,
            "no_stutter": True,
            "min_fps": 30,
            "required": False  # Stress test, not required to pass
        },
        timeout=30.0
    ))

    return steps


async def connect_to_game(build_output: str, platform: str):
    """Connect to running game for playtest."""
    if platform.startswith("godot"):
        from conductor.verifier.godot_ws_client import GodotWSClient
        client = GodotWSClient()
        await client.connect(build_output)
        return client
    elif platform == "roblox":
        from conductor.verifier.roblox_test_client import RobloxTestClient
        client = RobloxTestClient()
        await client.connect(build_output)
        return client
    else:
        from conductor.verifier.generic_test_client import GenericTestClient
        client = GenericTestClient()
        await client.connect(build_output)
        return client


async def execute_step(
    client,
    step: PlaytestStep,
    metrics: Dict[str, Any],
    open_world_ir: Any
) -> Dict[str, Any]:
    """Execute a single playtest step and update metrics."""
    result = await client.execute_action(step.action, step.params, step.expected)

    # Update metrics based on action
    if step.action == "move_player":
        # Track chunk loads/unloads from result
        if result.get("chunk_load_fired"):
            metrics["chunk_loads"] += 1
        if result.get("chunk_unload_fired"):
            metrics["chunk_unloads"] += 1
        if result.get("biome_changed"):
            metrics["biome_transitions"] += 1

        # Track FPS
        fps = result.get("fps", 0)
        if fps > 0:
            metrics["frame_times"].append(1000.0 / fps)
            metrics["min_fps"] = min(metrics["min_fps"], fps)

    elif step.action == "find_poi":
        if result.get("poi_found"):
            metrics["pois_discovered"].append(result.get("poi_type"))

    return result


# ──────────────────────────────────────────────────────────────────────────────
# Verifier entry point (called by CC3 verifier dispatch)
# ──────────────────────────────────────────────────────────────────────────────

async def verify_open_world(build_output: str, ir: Any) -> List[Dict[str, Any]]:
    """
    Main entry point for L4 Open World verification.
    Called by CC3's verifier runner with build output path and IR.
    Returns list of VerifierError (empty = pass).
    """
    from conductor.verifier.l3_cross_service import VerifierError

    errors = []

    if not ir.open_world:
        return errors

    try:
        result = await run_open_world_playtest(build_output, ir.open_world, ir.platforms[0] if ir.platforms else "godot")

        if not result.passed:
            for err in result.errors:
                errors.append(VerifierError(
                    message=err,
                    unit_id="l4_open_world",
                    level="L4",
                    details={"steps_completed": result.steps_completed, "metrics": result.metrics}
                ))

        # Additional assertions
        if result.metrics["chunk_loads"] == 0:
            errors.append(VerifierError(
                message="No chunk loads detected during open world playtest",
                unit_id="l4_open_world",
                level="L4"
            ))

        expected_pois = set(ir.open_world.poi_types)
        discovered = set(result.metrics["pois_discovered"])
        missing = expected_pois - discovered
        if missing:
            errors.append(VerifierError(
                message=f"POI types not discovered: {missing}",
                unit_id="l4_open_world",
                level="L4",
                details={"expected": list(expected_pois), "discovered": list(discovered)}
            ))

        if result.metrics["biome_transitions"] < 2:
            errors.append(VerifierError(
                message=f"Insufficient biome transitions: {result.metrics['biome_transitions']} (need >= 2)",
                unit_id="l4_open_world",
                level="L4"
            ))

        if result.metrics["min_fps"] < 30:
            errors.append(VerifierError(
                message=f"Frame rate dropped below threshold: {result.metrics['min_fps']:.1f} FPS",
                unit_id="l4_open_world",
                level="L4",
                details={"min_fps": result.metrics["min_fps"], "avg_fps": result.metrics["avg_fps"]}
            ))

    except Exception as e:
        errors.append(VerifierError(
            message=f"L4 Open World playtest crashed: {e}",
            unit_id="l4_open_world",
            level="L4"
        ))

    return errors
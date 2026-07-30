"""
L4 RTS Verifier — CC3 Phase 4 / CC4 Integration
================================================
Autonomous playtest for RTS games:
- Box-select unit group, issue move command, assert pathfinding reaches destination
- Attack enemy unit
- Queue resource gather cycle
- Construct one building
- Assert tech unlock fires after prerequisite is met
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import List, Dict, Any, Optional
import asyncio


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


async def run_rts_playtest(
    build_output: str,
    rts_ir: Any,
    platform: str
) -> PlaytestResult:
    """
    Main entry point for L4 RTS verification.
    Returns PlaytestResult with pass/fail and metrics.
    """
    errors = []
    steps_completed = 0
    metrics = {
        "units_selected": 0,
        "pathfinding_success": False,
        "attack_completed": False,
        "resources_gathered": 0,
        "buildings_constructed": 0,
        "tech_unlocked": [],
        "fog_of_war_tested": False,
        "formation_maintained": False,
        "supply_cap_enforced": False,
    }

    try:
        # Connect to running game
        client = await connect_to_game(build_output, platform)

        # Build test steps from IR
        steps = build_rts_test_steps(rts_ir, platform)

        for step in steps:
            try:
                result = await execute_step(client, step, metrics, rts_ir)
                steps_completed += 1

                if not result.get("success", False):
                    errors.append(f"Step '{step.name}' failed: {result.get('error', 'unknown')}")
                    if step.expected.get("required", True):
                        break

            except Exception as e:
                errors.append(f"Step '{step.name}' exception: {e}")
                if step.expected.get("required", True):
                    break

        # Final assertions
        if metrics["units_selected"] == 0:
            errors.append("No units were selected during playtest")

        if not metrics["pathfinding_success"]:
            errors.append("Pathfinding did not reach destination")

        if not metrics["attack_completed"]:
            errors.append("Attack command did not complete")

        if metrics["resources_gathered"] == 0:
            errors.append("Resource gathering did not increase resources")

        if metrics["buildings_constructed"] == 0:
            errors.append("No buildings were constructed")

        if rts_ir.tech_tree_depth > 0 and len(metrics["tech_unlocked"]) == 0:
            errors.append("Tech tree research did not unlock any technologies")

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


def build_rts_test_steps(rts_ir: Any, platform: str) -> List[PlaytestStep]:
    """Build test steps from RTS IR."""
    steps = []

    # Step 1: Launch skirmish vs AI
    steps.append(PlaytestStep(
        name="launch_skirmish",
        action="launch_game",
        params={
            "mode": "skirmish",
            "faction": rts_ir.factions[0] if rts_ir.factions else "player",
            "ai_difficulty": "easy",
            "map": "test_map"
        },
        expected={"game_started": True, "player_units_exist": True, "required": True},
        timeout=30.0
    ))

    # Step 2: Box-select starting units
    steps.append(PlaytestStep(
        name="box_select_units",
        action="box_select",
        params={"rect": [100, 100, 300, 300]},  # Screen coordinates
        expected={"units_selected": True, "selection_count": "> 0", "required": True},
        timeout=5.0
    ))

    # Step 3: Issue move command - test pathfinding
    steps.append(PlaytestStep(
        name="move_command_pathfinding",
        action="issue_command",
        params={"command": "move", "target": [50, 0, 50]},
        expected={
            "path_found": True,
            "path_algorithm": rts_ir.pathfinding_algo,
            "units_moving": True,
            "destination_reached": True,
            "required": True
        },
        timeout=20.0
    ))

    # Step 4: Attack enemy unit
    steps.append(PlaytestStep(
        name="attack_enemy",
        action="issue_command",
        params={"command": "attack", "target": "nearest_enemy"},
        expected={
            "attack_started": True,
            "enemy_damaged": True,
            "combat_resolved": True,
            "required": True
        },
        timeout=20.0
    ))

    # Step 5: Queue resource gather cycle
    worker_type = next(
        (u for u in rts_ir.unit_types if "worker" in u.lower() or "harvester" in u.lower() or "scv" in u.lower() or "probe" in u.lower() or "drone" in u.lower()),
        rts_ir.unit_types[0] if rts_ir.unit_types else "worker"
    )
    steps.append(PlaytestStep(
        name="resource_gather_cycle",
        action="issue_command",
        params={"command": "gather", "unit_type": worker_type, "target": "nearest_resource"},
        expected={
            "worker_dispatched": True,
            "resource_collected": True,
            "resources_increased": True,
            "required": True
        },
        timeout=30.0
    ))

    # Step 6: Construct building
    steps.append(PlaytestStep(
        name="construct_building",
        action="issue_command",
        params={"command": "build", "building": "barracks", "position": [60, 0, 60]},
        expected={
            "construction_started": True,
            "building_completed": True,
            "building_functional": True,
            "required": True
        },
        timeout=40.0
    ))

    # Step 7: Research tech (if tech tree exists)
    if rts_ir.tech_tree_depth > 0:
        steps.append(PlaytestStep(
            name="research_tech",
            action="issue_command",
            params={"command": "research", "tech": "tier_1_upgrade"},
            expected={
                "research_started": True,
                "research_completed": True,
                "tech_unlocked": True,
                "prerequisite_met": True,
                "required": True
            },
            timeout=40.0
        ))

    # Step 8: Fog of war test (if enabled)
    if rts_ir.fog_of_war:
        steps.append(PlaytestStep(
            name="fog_of_war_visibility",
            action="move_player_camera",
            params={"target": [100, 0, 100]},
            expected={
                "fog_revealed": True,
                "enemy_visible_in_radius": True,
                "fog_updates_realtime": True,
                "required": True
            },
            timeout=20.0
        ))

    # Step 9: Formation move test
    steps.append(PlaytestStep(
        name="formation_move",
        action="issue_command",
        params={"command": "move", "target": [200, 0, 200], "formation": "line"},
        expected={
            "formation_maintained": True,
            "all_units_reached": True,
            "required": False  # Nice to have
        },
        timeout=20.0
    ))

    # Step 10: Supply cap enforcement
    steps.append(PlaytestStep(
        name="supply_cap_test",
        action="spawn_units",
        params={"unit_type": rts_ir.unit_types[0] if rts_ir.unit_types else "marine", "count": rts_ir.max_concurrent_units + 5},
        expected={
            "spawned_up_to_cap": True,
            "excess_rejected": True,
            "supply_cap_enforced": True,
            "required": True
        },
        timeout=20.0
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
    rts_ir: Any
) -> Dict[str, Any]:
    """Execute a single playtest step and update metrics."""
    result = await client.execute_action(step.action, step.params, step.expected)

    # Update metrics based on action and result
    if step.action == "box_select":
        metrics["units_selected"] = result.get("selection_count", 0)

    elif step.action == "issue_command":
        cmd = step.params.get("command")
        if cmd == "move" and result.get("destination_reached"):
            metrics["pathfinding_success"] = True
        elif cmd == "attack" and result.get("combat_resolved"):
            metrics["attack_completed"] = True
        elif cmd == "gather" and result.get("resources_increased"):
            metrics["resources_gathered"] += 1
        elif cmd == "build" and result.get("building_completed"):
            metrics["buildings_constructed"] += 1
        elif cmd == "research" and result.get("tech_unlocked"):
            tech = step.params.get("tech", "unknown")
            metrics["tech_unlocked"].append(tech)
        elif cmd == "move" and result.get("formation_maintained"):
            metrics["formation_maintained"] = True

    elif step.action == "move_player_camera" and result.get("fog_revealed"):
        metrics["fog_of_war_tested"] = True

    elif step.action == "spawn_units" and result.get("supply_cap_enforced"):
        metrics["supply_cap_enforced"] = True

    return result


# ──────────────────────────────────────────────────────────────────────────────
# Verifier entry point (called by CC3 verifier dispatch)
# ──────────────────────────────────────────────────────────────────────────────

async def verify_rts(build_output: str, ir: Any) -> List[Dict[str, Any]]:
    """
    Main entry point for L4 RTS verification.
    Called by CC3's verifier runner with build output path and IR.
    Returns list of VerifierError (empty = pass).
    """
    from conductor.verifier.l3_cross_service import VerifierError

    errors = []

    if not ir.rts:
        return errors

    try:
        result = await run_rts_playtest(build_output, ir.rts, ir.platforms[0] if ir.platforms else "godot")

        if not result.passed:
            for err in result.errors:
                errors.append(VerifierError(
                    message=err,
                    unit_id="l4_rts",
                    level="L4",
                    details={"steps_completed": result.steps_completed, "metrics": result.metrics}
                ))

        # Additional assertions
        if result.steps_completed < 4:  # At least launch, select, move, attack
            errors.append(VerifierError(
                message=f"RTS playtest stopped early: only {result.steps_completed}/{result.steps_total} steps",
                unit_id="l4_rts",
                level="L4"
            ))

        if not result.metrics.get("pathfinding_success"):
            errors.append(VerifierError(
                message="Pathfinding failed to reach destination",
                unit_id="l4_rts",
                level="L4"
            ))

        if not result.metrics.get("attack_completed"):
            errors.append(VerifierError(
                message="Attack command did not complete successfully",
                unit_id="l4_rts",
                level="L4"
            ))

        if result.metrics.get("resources_gathered", 0) == 0:
            errors.append(VerifierError(
                message="Resource gathering did not increase resources",
                unit_id="l4_rts",
                level="L4"
            ))

        if result.metrics.get("buildings_constructed", 0) == 0:
            errors.append(VerifierError(
                message="No buildings constructed during playtest",
                unit_id="l4_rts",
                level="L4"
            ))

        if ir.rts.tech_tree_depth > 0 and len(result.metrics.get("tech_unlocked", [])) == 0:
            errors.append(VerifierError(
                message="Tech tree research did not unlock any technologies",
                unit_id="l4_rts",
                level="L4"
            ))

        if ir.rts.fog_of_war and not result.metrics.get("fog_of_war_tested"):
            errors.append(VerifierError(
                message="Fog of war system not tested",
                unit_id="l4_rts",
                level="L4"
            ))

    except Exception as e:
        errors.append(VerifierError(
            message=f"L4 RTS playtest crashed: {e}",
            unit_id="l4_rts",
            level="L4"
        ))

    return errors
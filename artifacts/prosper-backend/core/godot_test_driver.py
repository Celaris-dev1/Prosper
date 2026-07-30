"""
core/godot_test_driver.py
===========================
Autonomous gameplay test driver via the Godot editor plugin — Prosper v5.4.

Drives test plans through the Godot editor's running scene via WebSocket,
replacing Puppeteer for Godot game verification.

Uses the same WebSocket sessions as godot_command_dispatcher.py.
"""
from __future__ import annotations

import asyncio
import base64
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional

from core.godot_command_dispatcher import (
    dispatch_command, GodotCommand,
    CMD_PRESS_ACTION, CMD_RELEASE_ACTION, CMD_WAIT_FRAMES,
    CMD_SCREENSHOT, CMD_ASSERT_NODE_PROP, CMD_PLAY, CMD_STOP,
)


@dataclass
class TestAction:
    action_type: str        # press_action | release_action | wait_frames | screenshot |
                            # assert_node_property | assert_node_exists | click_position
    params: Dict[str, Any] = field(default_factory=dict)
    wait_frames: int = 10
    description: str = ""


@dataclass
class TestStep:
    name: str
    actions: List[TestAction]
    expected_state: Dict[str, Any] = field(default_factory=dict)
    timeout_seconds: float = 30.0


@dataclass
class TestPlan:
    game_title: str
    steps: List[TestStep]
    platform: str = "godot+gdscript"


@dataclass
class TestResult:
    passed: bool
    steps_run: int = 0
    steps_failed: int = 0
    screenshots: List[str] = field(default_factory=list)
    assertion_failures: List[str] = field(default_factory=list)
    duration_seconds: float = 0.0

    def to_dict(self) -> dict:
        return {
            "passed":             self.passed,
            "steps_run":          self.steps_run,
            "steps_failed":       self.steps_failed,
            "screenshots":        self.screenshots,
            "assertion_failures": self.assertion_failures,
            "duration_seconds":   round(self.duration_seconds, 2),
        }


async def take_screenshot(
    session_id: str,
    ws_sessions: Dict,
    save_path: str,
) -> Optional[str]:
    """Take a screenshot via the plugin and save it to save_path."""
    result = await dispatch_command(
        session_id,
        GodotCommand(CMD_SCREENSHOT, {}, session_id, timeout_seconds=20.0),
        ws_sessions,
    )
    if result.success and result.response:
        b64 = result.response.get("image_base64", "")
        if b64:
            try:
                img_bytes = base64.b64decode(b64)
                Path(save_path).parent.mkdir(parents=True, exist_ok=True)
                Path(save_path).write_bytes(img_bytes)
                return save_path
            except Exception:
                pass
    return None


async def run_test_plan(
    plan: TestPlan,
    session_id: str,
    ws_sessions: Dict,
) -> TestResult:
    """Execute a test plan against a running Godot scene via the plugin."""
    start = time.monotonic()
    result = TestResult(passed=True)

    # Start the scene
    await dispatch_command(session_id, GodotCommand(CMD_PLAY, {}, session_id), ws_sessions)
    await asyncio.sleep(2.0)  # Allow scene to initialize

    for step in plan.steps:
        step_failed = False

        for action in step.actions:
            try:
                if action.action_type == "press_action":
                    cmd = GodotCommand(CMD_PRESS_ACTION, {"action": action.params.get("action", "")}, session_id)
                    await dispatch_command(session_id, cmd, ws_sessions)

                elif action.action_type == "release_action":
                    cmd = GodotCommand(CMD_RELEASE_ACTION, {"action": action.params.get("action", "")}, session_id)
                    await dispatch_command(session_id, cmd, ws_sessions)

                elif action.action_type == "wait_frames":
                    frames = action.params.get("frames", action.wait_frames)
                    cmd = GodotCommand(CMD_WAIT_FRAMES, {"frames": frames}, session_id)
                    await dispatch_command(session_id, cmd, ws_sessions)
                    await asyncio.sleep(frames / 60.0)

                elif action.action_type == "screenshot":
                    save_path = action.params.get("save_path",
                        f"/tmp/godot_test_{session_id}_{step.name}_{len(result.screenshots)}.png")
                    path = await take_screenshot(session_id, ws_sessions, save_path)
                    if path:
                        result.screenshots.append(path)

                elif action.action_type == "assert_node_property":
                    node_path = action.params.get("node_path", "")
                    prop      = action.params.get("property", "")
                    expected  = action.params.get("expected")
                    cmd = GodotCommand(
                        CMD_ASSERT_NODE_PROP,
                        {"path": node_path, "property": prop, "expected": expected},
                        session_id,
                    )
                    cmd_result = await dispatch_command(session_id, cmd, ws_sessions)
                    if not cmd_result.success:
                        actual = (cmd_result.response or {}).get("actual", "?")
                        msg = (f"Step '{step.name}': {node_path}.{prop} = {actual!r}, "
                               f"expected {expected!r}")
                        result.assertion_failures.append(msg)
                        step_failed = True

                elif action.action_type == "assert_node_exists":
                    # Use select_node and check success
                    from core.godot_command_dispatcher import CMD_SELECT_NODE
                    node_path = action.params.get("node_path", "")
                    cmd = GodotCommand(CMD_SELECT_NODE, {"path": node_path}, session_id)
                    cmd_result = await dispatch_command(session_id, cmd, ws_sessions)
                    if not cmd_result.success:
                        result.assertion_failures.append(
                            f"Step '{step.name}': Node not found: {node_path}")
                        step_failed = True

                elif action.action_type == "click_position":
                    # Simulate a click at screen position
                    x, y = action.params.get("x", 0), action.params.get("y", 0)
                    from core.godot_command_dispatcher import CMD_RUN_SCRIPT
                    script = (
                        f"func run():\n"
                        f"    var vp = Engine.get_main_loop().root.get_viewport()\n"
                        f"    var ev = InputEventMouseButton.new()\n"
                        f"    ev.position = Vector2({x}, {y})\n"
                        f"    ev.button_index = MOUSE_BUTTON_LEFT\n"
                        f"    ev.pressed = true\n"
                        f"    vp.push_input(ev)\n"
                    )
                    cmd = GodotCommand(CMD_RUN_SCRIPT, {"script": script}, session_id)
                    await dispatch_command(session_id, cmd, ws_sessions)

            except Exception as e:
                result.assertion_failures.append(
                    f"Step '{step.name}' action '{action.action_type}' error: {e}")
                step_failed = True

        result.steps_run += 1
        if step_failed:
            result.steps_failed += 1

    # Stop the scene
    await dispatch_command(session_id, GodotCommand(CMD_STOP, {}, session_id), ws_sessions)

    result.passed = result.steps_failed == 0
    result.duration_seconds = time.monotonic() - start
    return result


def generate_test_plan_from_spec(game_spec: dict) -> TestPlan:
    """Generate a genre-appropriate default test plan from a game spec."""
    genre = game_spec.get("genre", "platformer").lower()
    title = game_spec.get("title", "Game")

    if "shooter" in genre:
        steps = _shooter_steps()
    elif "rpg" in genre or "adventure" in genre:
        steps = _rpg_steps()
    elif "platformer" in genre or "obby" in genre:
        steps = _platformer_steps()
    elif "racing" in genre:
        steps = _racing_steps()
    else:
        steps = _generic_steps()

    return TestPlan(game_title=title, steps=steps)


def _platformer_steps() -> List[TestStep]:
    return [
        TestStep("Scene loads", [
            TestAction("wait_frames", {"frames": 60}, description="Wait for scene init"),
            TestAction("screenshot", {}, description="Capture initial state"),
            TestAction("assert_node_exists", {"node_path": "Player"}, description="Player exists"),
        ]),
        TestStep("Player moves right", [
            TestAction("press_action",   {"action": "move_right"}),
            TestAction("wait_frames",    {"frames": 30}),
            TestAction("screenshot",     {}),
            TestAction("release_action", {"action": "move_right"}),
        ]),
        TestStep("Player jumps", [
            TestAction("press_action",   {"action": "jump"}),
            TestAction("wait_frames",    {"frames": 20}),
            TestAction("screenshot",     {}),
            TestAction("release_action", {"action": "jump"}),
            TestAction("wait_frames",    {"frames": 30}),
        ]),
    ]


def _shooter_steps() -> List[TestStep]:
    return [
        TestStep("Scene loads", [
            TestAction("wait_frames", {"frames": 60}),
            TestAction("screenshot",  {}),
            TestAction("assert_node_exists", {"node_path": "Player"}),
        ]),
        TestStep("Player fires", [
            TestAction("press_action",   {"action": "fire"}),
            TestAction("wait_frames",    {"frames": 10}),
            TestAction("release_action", {"action": "fire"}),
            TestAction("wait_frames",    {"frames": 20}),
            TestAction("screenshot",     {}),
        ]),
        TestStep("Player moves", [
            TestAction("press_action",   {"action": "move_forward"}),
            TestAction("wait_frames",    {"frames": 30}),
            TestAction("screenshot",     {}),
            TestAction("release_action", {"action": "move_forward"}),
        ]),
    ]


def _rpg_steps() -> List[TestStep]:
    return [
        TestStep("Scene loads and UI shows", [
            TestAction("wait_frames",    {"frames": 90}),
            TestAction("screenshot",     {}),
            TestAction("assert_node_exists", {"node_path": "Player"}),
            TestAction("assert_node_exists", {"node_path": "UI"}),
        ]),
        TestStep("Player moves to NPC", [
            TestAction("press_action",   {"action": "move_forward"}),
            TestAction("wait_frames",    {"frames": 60}),
            TestAction("screenshot",     {}),
            TestAction("release_action", {"action": "move_forward"}),
        ]),
    ]


def _racing_steps() -> List[TestStep]:
    return [
        TestStep("Race scene loads", [
            TestAction("wait_frames", {"frames": 90}),
            TestAction("screenshot",  {}),
        ]),
        TestStep("Vehicle accelerates", [
            TestAction("press_action",   {"action": "accelerate"}),
            TestAction("wait_frames",    {"frames": 60}),
            TestAction("screenshot",     {}),
            TestAction("release_action", {"action": "accelerate"}),
        ]),
    ]


def _generic_steps() -> List[TestStep]:
    return [
        TestStep("Scene loads", [
            TestAction("wait_frames", {"frames": 60}),
            TestAction("screenshot",  {}),
        ]),
        TestStep("Basic input response", [
            TestAction("press_action",   {"action": "ui_accept"}),
            TestAction("wait_frames",    {"frames": 30}),
            TestAction("screenshot",     {}),
            TestAction("release_action", {"action": "ui_accept"}),
        ]),
    ]

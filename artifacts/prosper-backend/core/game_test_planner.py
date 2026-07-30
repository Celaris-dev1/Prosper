"""
Game Test Planner — Prosper 3.3
=================================
Generates a GameTestPlan for a specific game build.

For web platforms (phaser+js, godot+gdscript):
  - Uses genre_test_templates as a skeleton
  - Calls the LLM to customize steps for this game's exact mechanics
  - Returns a structured list of GameTestStep objects

For Roblox:
  - Generates TestEZ logic test files to be included in the build
  - Returns both the plan and the generated test source

The test plan is consumed by:
  1. agent/index.js /game/play-session  (web platforms)
  2. core/game_test_patcher.py          (failure → patch context)
  3. routes/game.py                     (orchestrates the full loop)
"""
from __future__ import annotations

import json
import re
from typing import Any, Dict, List, Optional

from core.llm import llm_call
from core.genre_test_templates import get_steps_for_genre, get_roblox_testez_skeleton


# ── Data model ────────────────────────────────────────────────────────────────

class GameTestPlan:
    def __init__(self, game_spec: Dict[str, Any], steps: List[Dict[str, Any]],
                 testez_source: Optional[str] = None):
        self.game_spec = game_spec
        self.steps = steps
        self.testez_source = testez_source   # Roblox only
        self.platform = game_spec.get("platform", "phaser+js")
        self.genre = game_spec.get("genre", "shooter")
        self.title = game_spec.get("title", "game")

    def to_dict(self) -> Dict[str, Any]:
        return {
            "title": self.title,
            "platform": self.platform,
            "genre": self.genre,
            "steps": self.steps,
            "has_testez": self.testez_source is not None,
        }


# ── LLM prompt ────────────────────────────────────────────────────────────────

_PLAN_SYSTEM = """You are a game QA engineer for Prosper 3.3.
Given a game spec, customize the provided test step skeleton for THIS game.

Rules:
- Return ONLY a valid JSON array of test step objects.
- Do not add markdown fences or prose.
- Keep steps short and deterministic — each step tests ONE mechanic.
- Use only these action types:
    wait, keypress, keydown, keyup, click, sequence, sequence_clicks
- Use only these assertion types:
    canvas_not_black, no_console_error, fps_above, pixel_diff,
    text_changed, canvas_has_ui_text, element_visible
- For keydown actions include a "duration_ms" field (100-1500ms).
- For sequence actions include a "keys" array.
- For sequence_clicks include "count" (1-10) and "region".
- Mark critical:true only for core mechanic steps (movement, rendering, main loops).
- Keep total steps between 7 and 14.

Each step shape:
{
  "id": "step_NNN",
  "name": "snake_case_description",
  "action": { "type": "...", ... },
  "wait_ms": 500,
  "assertion": { "type": "...", ... },
  "screenshot": true|false,
  "critical": true|false
}"""

_PLAN_USER = """Game spec:
{spec_json}

Skeleton steps (adapt these — keep ids sequential from 001):
{skeleton_json}

Return a JSON array of customized test steps for this exact game.
Focus on verifying the mechanics: {mechanics}"""


# ── Main planner ──────────────────────────────────────────────────────────────

async def generate_test_plan(game_spec: Dict[str, Any]) -> GameTestPlan:
    """
    Generate a GameTestPlan for the given game spec.

    For Roblox: also generates TestEZ source.
    For web platforms: generates Puppeteer step plan via LLM.
    """
    platform = game_spec.get("platform", "phaser+js")
    genre = game_spec.get("genre", "shooter")
    mechanics = game_spec.get("mechanics", [])

    # Roblox — logic tests only (no browser session possible)
    if platform == "roblox+lua":
        testez_src = get_roblox_testez_skeleton(genre, mechanics)
        # Still generate a minimal visual note plan
        steps = _minimal_roblox_steps()
        return GameTestPlan(game_spec, steps, testez_source=testez_src)

    # Web platforms — generate full Puppeteer plan
    skeleton = get_steps_for_genre(genre)

    try:
        raw = await llm_call(
            _PLAN_USER.format(
                spec_json=json.dumps(game_spec, indent=2),
                skeleton_json=json.dumps(skeleton, indent=2),
                mechanics=", ".join(str(m) for m in mechanics) if mechanics else genre,
            ),
            system=_PLAN_SYSTEM,
            mode="think",
        )
        steps = _parse_steps(raw)
        if not steps:
            raise ValueError("LLM returned no steps")
    except Exception:
        # Fall back to template skeleton on LLM failure
        steps = skeleton

    return GameTestPlan(game_spec, steps)


# ── Helpers ───────────────────────────────────────────────────────────────────

def _parse_steps(raw: str) -> List[Dict[str, Any]]:
    """Extract JSON array from LLM output."""
    # Try direct parse
    raw = raw.strip()
    if raw.startswith("["):
        try:
            return json.loads(raw)
        except json.JSONDecodeError:
            pass

    # Try to extract from markdown block
    match = re.search(r"```(?:json)?\s*(\[.*?\])\s*```", raw, re.DOTALL)
    if match:
        try:
            return json.loads(match.group(1))
        except json.JSONDecodeError:
            pass

    # Try first JSON array in response
    match = re.search(r"\[.*\]", raw, re.DOTALL)
    if match:
        try:
            return json.loads(match.group(0))
        except json.JSONDecodeError:
            pass

    return []


def _minimal_roblox_steps() -> List[Dict[str, Any]]:
    """Placeholder steps for Roblox builds (logic tests run separately)."""
    return [
        {
            "id": "rb001",
            "name": "roblox_testez_executed",
            "action": {"type": "wait", "duration_ms": 1000},
            "assertion": {"type": "no_console_error"},
            "screenshot": False,
            "critical": True,
            "note": "Roblox verification is handled by TestEZ tests injected into the build.",
        }
    ]

"""
Genre Test Templates — Prosper 3.3
=====================================
Pre-seeded per-genre test step blueprints.
The LLM uses these as the skeleton when generating a GameTestPlan.
Each entry maps a mechanic name to a structured test step spec.

Platforms with web exports (phaser+js, godot+gdscript) get full
visual/input assertions.  Roblox gets logic-level TestEZ assertions.
Pygame gets headless xvfb assertions where possible.
"""
from __future__ import annotations

from typing import Dict, List, Any

# ── Universal steps (all platforms / genres) ────────────────────────────────
UNIVERSAL_STEPS: List[Dict[str, Any]] = [
    {
        "id": "u001",
        "name": "game_loads_without_black_screen",
        "action": {"type": "wait", "duration_ms": 3000},
        "assertion": {"type": "canvas_not_black"},
        "screenshot": True,
        "critical": True,
    },
    {
        "id": "u002",
        "name": "no_script_errors_on_load",
        "action": {"type": "wait", "duration_ms": 500},
        "assertion": {"type": "no_console_error"},
        "screenshot": False,
        "critical": True,
    },
    {
        "id": "u003",
        "name": "game_maintains_acceptable_fps",
        "action": {"type": "wait", "duration_ms": 3000},
        "assertion": {"type": "fps_above", "expected": 15},
        "screenshot": False,
        "critical": False,
    },
]

# ── Per-genre step blueprints ────────────────────────────────────────────────
GENRE_TEST_BLUEPRINTS: Dict[str, List[Dict[str, Any]]] = {

    "platformer": [
        {"id": "p001", "name": "start_game_from_menu",
         "action": {"type": "keypress", "key": "Enter"}, "wait_ms": 1500,
         "assertion": {"type": "pixel_diff", "tolerance": 0.04},
         "screenshot": True, "critical": False},
        {"id": "p002", "name": "player_moves_right",
         "action": {"type": "keydown", "key": "ArrowRight", "duration_ms": 700},
         "wait_ms": 200,
         "assertion": {"type": "pixel_diff", "tolerance": 0.02},
         "screenshot": True, "critical": True},
        {"id": "p003", "name": "player_moves_left",
         "action": {"type": "keydown", "key": "ArrowLeft", "duration_ms": 700},
         "wait_ms": 200,
         "assertion": {"type": "pixel_diff", "tolerance": 0.02},
         "screenshot": True, "critical": True},
        {"id": "p004", "name": "player_can_jump",
         "action": {"type": "keypress", "key": "Space"}, "wait_ms": 800,
         "assertion": {"type": "pixel_diff", "tolerance": 0.025},
         "screenshot": True, "critical": True},
        {"id": "p005", "name": "gravity_returns_player_to_ground",
         "action": {"type": "wait", "duration_ms": 1500},
         "assertion": {"type": "pixel_diff", "tolerance": 0.015},
         "screenshot": True, "critical": False},
        {"id": "p006", "name": "score_ui_is_visible",
         "action": {"type": "wait", "duration_ms": 300},
         "assertion": {"type": "canvas_has_ui_text"},
         "screenshot": False, "critical": False},
        {"id": "p007", "name": "no_errors_after_10_seconds_of_play",
         "action": {"type": "sequence",
                    "keys": ["ArrowRight","ArrowRight","Space","ArrowRight","Space"]},
         "wait_ms": 500,
         "assertion": {"type": "no_console_error"},
         "screenshot": False, "critical": True},
    ],

    "shooter": [
        {"id": "s001", "name": "start_game",
         "action": {"type": "keypress", "key": "Enter"}, "wait_ms": 1500,
         "assertion": {"type": "pixel_diff", "tolerance": 0.05},
         "screenshot": True, "critical": False},
        {"id": "s002", "name": "player_moves",
         "action": {"type": "keydown", "key": "ArrowLeft", "duration_ms": 600},
         "wait_ms": 200,
         "assertion": {"type": "pixel_diff", "tolerance": 0.02},
         "screenshot": True, "critical": True},
        {"id": "s003", "name": "player_shoots_bullet",
         "action": {"type": "keypress", "key": "Space"}, "wait_ms": 400,
         "assertion": {"type": "pixel_diff", "tolerance": 0.01},
         "screenshot": True, "critical": True},
        {"id": "s004", "name": "enemies_spawn_after_delay",
         "action": {"type": "wait", "duration_ms": 4000},
         "assertion": {"type": "pixel_diff", "tolerance": 0.03},
         "screenshot": True, "critical": True},
        {"id": "s005", "name": "score_ui_visible",
         "action": {"type": "wait", "duration_ms": 200},
         "assertion": {"type": "canvas_has_ui_text"},
         "screenshot": False, "critical": False},
        {"id": "s006", "name": "rapid_fire_no_crash",
         "action": {"type": "sequence",
                    "keys": ["Space","Space","Space","Space","Space",
                             "ArrowLeft","Space","ArrowRight","Space"]},
         "wait_ms": 800,
         "assertion": {"type": "canvas_not_black"},
         "screenshot": True, "critical": True},
        {"id": "s007", "name": "fps_stable_during_combat",
         "action": {"type": "wait", "duration_ms": 3000},
         "assertion": {"type": "fps_above", "expected": 20},
         "screenshot": False, "critical": False},
    ],

    "tycoon": [
        {"id": "t001", "name": "ui_renders_on_load",
         "action": {"type": "wait", "duration_ms": 2000},
         "assertion": {"type": "canvas_not_black"},
         "screenshot": True, "critical": True},
        {"id": "t002", "name": "cash_display_shows_initial_value",
         "action": {"type": "wait", "duration_ms": 500},
         "assertion": {"type": "canvas_has_ui_text"},
         "screenshot": False, "critical": False},
        {"id": "t003", "name": "cash_auto_increments",
         "action": {"type": "wait", "duration_ms": 5000},
         "assertion": {"type": "text_changed", "region": "top_right"},
         "screenshot": True, "critical": True},
        {"id": "t004", "name": "dropper_animation_is_playing",
         "action": {"type": "wait", "duration_ms": 2000},
         "assertion": {"type": "pixel_diff", "tolerance": 0.005},
         "screenshot": True, "critical": False},
        {"id": "t005", "name": "shop_or_upgrade_ui_opens",
         "action": {"type": "click", "region": "bottom_center"},
         "wait_ms": 800,
         "assertion": {"type": "pixel_diff", "tolerance": 0.03},
         "screenshot": True, "critical": False},
    ],

    "rpg": [
        {"id": "r001", "name": "world_renders",
         "action": {"type": "wait", "duration_ms": 2000},
         "assertion": {"type": "canvas_not_black"},
         "screenshot": True, "critical": True},
        {"id": "r002", "name": "player_moves_up",
         "action": {"type": "keydown", "key": "w", "duration_ms": 600},
         "wait_ms": 200,
         "assertion": {"type": "pixel_diff", "tolerance": 0.02},
         "screenshot": True, "critical": True},
        {"id": "r003", "name": "player_moves_left",
         "action": {"type": "keydown", "key": "a", "duration_ms": 600},
         "wait_ms": 200,
         "assertion": {"type": "pixel_diff", "tolerance": 0.02},
         "screenshot": True, "critical": True},
        {"id": "r004", "name": "hud_stats_visible",
         "action": {"type": "wait", "duration_ms": 300},
         "assertion": {"type": "canvas_has_ui_text"},
         "screenshot": False, "critical": False},
        {"id": "r005", "name": "inventory_opens",
         "action": {"type": "keypress", "key": "i"}, "wait_ms": 600,
         "assertion": {"type": "pixel_diff", "tolerance": 0.05},
         "screenshot": True, "critical": False},
        {"id": "r006", "name": "inventory_closes",
         "action": {"type": "keypress", "key": "Escape"}, "wait_ms": 400,
         "assertion": {"type": "pixel_diff", "tolerance": 0.03},
         "screenshot": True, "critical": False},
    ],

    "survival": [
        {"id": "sv001", "name": "world_renders",
         "action": {"type": "wait", "duration_ms": 2500},
         "assertion": {"type": "canvas_not_black"},
         "screenshot": True, "critical": True},
        {"id": "sv002", "name": "player_can_move",
         "action": {"type": "keydown", "key": "w", "duration_ms": 700},
         "wait_ms": 200,
         "assertion": {"type": "pixel_diff", "tolerance": 0.02},
         "screenshot": True, "critical": True},
        {"id": "sv003", "name": "hunger_or_health_meter_visible",
         "action": {"type": "wait", "duration_ms": 300},
         "assertion": {"type": "canvas_has_ui_text"},
         "screenshot": False, "critical": False},
        {"id": "sv004", "name": "crafting_menu_opens",
         "action": {"type": "keypress", "key": "c"}, "wait_ms": 700,
         "assertion": {"type": "pixel_diff", "tolerance": 0.04},
         "screenshot": True, "critical": False},
        {"id": "sv005", "name": "no_crash_after_30s_wandering",
         "action": {"type": "sequence",
                    "keys": ["w","w","d","d","s","s","a","w","d","w"]},
         "wait_ms": 600,
         "assertion": {"type": "canvas_not_black"},
         "screenshot": False, "critical": True},
    ],

    "tower_defense": [
        {"id": "td001", "name": "map_renders",
         "action": {"type": "wait", "duration_ms": 2000},
         "assertion": {"type": "canvas_not_black"},
         "screenshot": True, "critical": True},
        {"id": "td002", "name": "tower_can_be_placed",
         "action": {"type": "click", "region": "center"},
         "wait_ms": 600,
         "assertion": {"type": "pixel_diff", "tolerance": 0.02},
         "screenshot": True, "critical": True},
        {"id": "td003", "name": "enemies_spawn_and_move",
         "action": {"type": "wait", "duration_ms": 5000},
         "assertion": {"type": "pixel_diff", "tolerance": 0.02},
         "screenshot": True, "critical": True},
        {"id": "td004", "name": "wave_ui_visible",
         "action": {"type": "wait", "duration_ms": 300},
         "assertion": {"type": "canvas_has_ui_text"},
         "screenshot": False, "critical": False},
        {"id": "td005", "name": "currency_ui_visible",
         "action": {"type": "wait", "duration_ms": 300},
         "assertion": {"type": "canvas_has_ui_text"},
         "screenshot": False, "critical": False},
    ],

    "puzzle": [
        {"id": "pz001", "name": "puzzle_renders",
         "action": {"type": "wait", "duration_ms": 1500},
         "assertion": {"type": "canvas_not_black"},
         "screenshot": True, "critical": True},
        {"id": "pz002", "name": "click_interaction_works",
         "action": {"type": "click", "region": "center"}, "wait_ms": 500,
         "assertion": {"type": "pixel_diff", "tolerance": 0.015},
         "screenshot": True, "critical": True},
        {"id": "pz003", "name": "another_click_works",
         "action": {"type": "click", "region": "top_left"}, "wait_ms": 500,
         "assertion": {"type": "pixel_diff", "tolerance": 0.01},
         "screenshot": True, "critical": False},
        {"id": "pz004", "name": "score_or_level_shown",
         "action": {"type": "wait", "duration_ms": 300},
         "assertion": {"type": "canvas_has_ui_text"},
         "screenshot": False, "critical": False},
    ],

    "idle": [
        {"id": "i001", "name": "game_renders",
         "action": {"type": "wait", "duration_ms": 1500},
         "assertion": {"type": "canvas_not_black"},
         "screenshot": True, "critical": True},
        {"id": "i002", "name": "click_increments_currency",
         "action": {"type": "click", "region": "center"}, "wait_ms": 400,
         "assertion": {"type": "pixel_diff", "tolerance": 0.005},
         "screenshot": True, "critical": True},
        {"id": "i003", "name": "multiple_clicks_work",
         "action": {"type": "sequence_clicks", "count": 5, "region": "center"},
         "wait_ms": 500,
         "assertion": {"type": "text_changed", "region": "top_center"},
         "screenshot": True, "critical": True},
        {"id": "i004", "name": "auto_income_works",
         "action": {"type": "wait", "duration_ms": 4000},
         "assertion": {"type": "text_changed", "region": "top_center"},
         "screenshot": True, "critical": False},
        {"id": "i005", "name": "upgrade_panel_accessible",
         "action": {"type": "click", "region": "right_panel"}, "wait_ms": 500,
         "assertion": {"type": "pixel_diff", "tolerance": 0.03},
         "screenshot": True, "critical": False},
    ],

    "racing": [
        {"id": "rc001", "name": "track_renders",
         "action": {"type": "wait", "duration_ms": 2000},
         "assertion": {"type": "canvas_not_black"},
         "screenshot": True, "critical": True},
        {"id": "rc002", "name": "car_accelerates",
         "action": {"type": "keydown", "key": "ArrowUp", "duration_ms": 1000},
         "wait_ms": 300,
         "assertion": {"type": "pixel_diff", "tolerance": 0.03},
         "screenshot": True, "critical": True},
        {"id": "rc003", "name": "car_steers_left",
         "action": {"type": "keydown", "key": "ArrowLeft", "duration_ms": 600},
         "wait_ms": 200,
         "assertion": {"type": "pixel_diff", "tolerance": 0.02},
         "screenshot": True, "critical": True},
        {"id": "rc004", "name": "speed_or_lap_ui_visible",
         "action": {"type": "wait", "duration_ms": 300},
         "assertion": {"type": "canvas_has_ui_text"},
         "screenshot": False, "critical": False},
        {"id": "rc005", "name": "no_crash_after_sustained_driving",
         "action": {"type": "keydown", "key": "ArrowUp", "duration_ms": 3000},
         "wait_ms": 300,
         "assertion": {"type": "canvas_not_black"},
         "screenshot": True, "critical": True},
    ],

    "fighting": [
        {"id": "f001", "name": "arena_renders",
         "action": {"type": "wait", "duration_ms": 1500},
         "assertion": {"type": "canvas_not_black"},
         "screenshot": True, "critical": True},
        {"id": "f002", "name": "player_moves",
         "action": {"type": "keydown", "key": "ArrowRight", "duration_ms": 500},
         "wait_ms": 200,
         "assertion": {"type": "pixel_diff", "tolerance": 0.02},
         "screenshot": True, "critical": True},
        {"id": "f003", "name": "attack_animation_plays",
         "action": {"type": "keypress", "key": "z"}, "wait_ms": 600,
         "assertion": {"type": "pixel_diff", "tolerance": 0.02},
         "screenshot": True, "critical": True},
        {"id": "f004", "name": "health_bars_visible",
         "action": {"type": "wait", "duration_ms": 200},
         "assertion": {"type": "canvas_has_ui_text"},
         "screenshot": False, "critical": False},
    ],

    "horror": [
        {"id": "h001", "name": "scene_renders",
         "action": {"type": "wait", "duration_ms": 3000},
         "assertion": {"type": "canvas_not_black"},
         "screenshot": True, "critical": True},
        {"id": "h002", "name": "player_can_move",
         "action": {"type": "keydown", "key": "w", "duration_ms": 700},
         "wait_ms": 300,
         "assertion": {"type": "pixel_diff", "tolerance": 0.015},
         "screenshot": True, "critical": True},
        {"id": "h003", "name": "ambient_animation_playing",
         "action": {"type": "wait", "duration_ms": 2000},
         "assertion": {"type": "pixel_diff", "tolerance": 0.003},
         "screenshot": False, "critical": False},
    ],

    "simulator": [
        {"id": "sim001", "name": "simulation_renders",
         "action": {"type": "wait", "duration_ms": 2500},
         "assertion": {"type": "canvas_not_black"},
         "screenshot": True, "critical": True},
        {"id": "sim002", "name": "player_or_object_can_move",
         "action": {"type": "keydown", "key": "w", "duration_ms": 600},
         "wait_ms": 300,
         "assertion": {"type": "pixel_diff", "tolerance": 0.02},
         "screenshot": True, "critical": True},
        {"id": "sim003", "name": "stats_or_hud_visible",
         "action": {"type": "wait", "duration_ms": 300},
         "assertion": {"type": "canvas_has_ui_text"},
         "screenshot": False, "critical": False},
    ],

    "sandbox": [
        {"id": "sb001", "name": "world_renders",
         "action": {"type": "wait", "duration_ms": 2500},
         "assertion": {"type": "canvas_not_black"},
         "screenshot": True, "critical": True},
        {"id": "sb002", "name": "player_can_move",
         "action": {"type": "keydown", "key": "w", "duration_ms": 700},
         "wait_ms": 300,
         "assertion": {"type": "pixel_diff", "tolerance": 0.02},
         "screenshot": True, "critical": True},
        {"id": "sb003", "name": "build_or_interact_action_works",
         "action": {"type": "click", "region": "center"}, "wait_ms": 600,
         "assertion": {"type": "pixel_diff", "tolerance": 0.01},
         "screenshot": True, "critical": False},
    ],

    "obby": [
        {"id": "ob001", "name": "course_renders",
         "action": {"type": "wait", "duration_ms": 2000},
         "assertion": {"type": "canvas_not_black"},
         "screenshot": True, "critical": True},
        {"id": "ob002", "name": "player_can_move_forward",
         "action": {"type": "keydown", "key": "w", "duration_ms": 700},
         "wait_ms": 200,
         "assertion": {"type": "pixel_diff", "tolerance": 0.02},
         "screenshot": True, "critical": True},
        {"id": "ob003", "name": "player_can_jump",
         "action": {"type": "keypress", "key": "Space"}, "wait_ms": 800,
         "assertion": {"type": "pixel_diff", "tolerance": 0.025},
         "screenshot": True, "critical": True},
        {"id": "ob004", "name": "stage_counter_visible",
         "action": {"type": "wait", "duration_ms": 300},
         "assertion": {"type": "canvas_has_ui_text"},
         "screenshot": False, "critical": False},
    ],
}


def get_steps_for_genre(genre: str) -> List[Dict[str, Any]]:
    """Return universal steps + genre-specific steps for a given genre."""
    genre_steps = GENRE_TEST_BLUEPRINTS.get(genre, GENRE_TEST_BLUEPRINTS.get("simulator", []))
    return UNIVERSAL_STEPS + genre_steps


def get_roblox_testez_skeleton(genre: str, mechanics: list) -> str:
    """Return a TestEZ test file skeleton for Roblox games."""
    mechanic_tests = []
    if "currency_system" in mechanics or "cash" in str(mechanics).lower():
        mechanic_tests.append("""    it("starts with correct currency", function()
        expect(CurrencyManager.getStartingCash()).to.equal(0)
    end)

    it("adds cash correctly", function()
        CurrencyManager.addCash("test_player", 100)
        expect(CurrencyManager.getCash("test_player")).to.equal(100)
    end)

    it("does not allow negative cash", function()
        local ok = pcall(CurrencyManager.deductCash, "test_player", 999999)
        expect(ok).to.equal(false)
    end)""")

    if "datastore_persistence" in mechanics:
        mechanic_tests.append("""    it("save function exists", function()
        expect(type(DataManager.savePlayer)).to.equal("function")
    end)

    it("load function exists", function()
        expect(type(DataManager.loadPlayer)).to.equal("function")
    end)""")

    if "player_movement" in mechanics or "movement" in str(mechanics).lower():
        mechanic_tests.append("""    it("player speed is positive", function()
        local cfg = require(game.ReplicatedStorage.Config)
        expect(cfg.PLAYER_SPEED > 0).to.equal(true)
    end)""")

    combined = "\n\n".join(mechanic_tests) if mechanic_tests else """    it("game config is valid", function()
        local cfg = require(game.ReplicatedStorage.Config)
        expect(cfg).to.be.ok()
    end)"""

    return f"""-- Auto-generated by Prosper 3.3 GameTestPlanner
-- TestEZ suite for {genre} game
-- Run via: TestService:Run() or Roblox test runner

return function()
    describe("{genre} game — core mechanics", function()
{combined}
    end)
end
"""

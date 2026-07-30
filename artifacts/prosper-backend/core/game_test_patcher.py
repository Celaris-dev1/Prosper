"""
Game Test Patcher — Prosper 3.3
=================================
Converts a game session report into targeted patch context for the LLM.

Unlike the normal patcher which works from static verifier output,
the game patcher works from LIVE test session results:
  - Which mechanics failed and why
  - What the console reported during each step
  - What Gemini Vision saw in the screenshot
  - Platform-specific root cause hints

The output is injected into the patch prompt so the LLM fixes
the exact broken mechanic — not the whole file.
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional


# ── Platform + mechanic → root cause knowledge base ──────────────────────────

_ROOT_CAUSE_HINTS: Dict[str, Dict[str, str]] = {
    "godot+gdscript": {
        "player_moves": (
            "CharacterBody2D must implement _physics_process(delta). "
            "velocity.x = SPEED * direction then call move_and_slide(). "
            "Node2D does NOT have velocity — extend CharacterBody2D."
        ),
        "player_can_jump": (
            "Check is_on_floor() before applying jump velocity. "
            "Map the jump input: Input.is_action_just_pressed('ui_accept') or 'jump'. "
            "Apply: velocity.y = -JUMP_FORCE then move_and_slide()."
        ),
        "gravity": (
            "Add gravity in _physics_process: "
            "if not is_on_floor(): velocity.y += gravity * delta. "
            "gravity constant ~980 works for most platformers."
        ),
        "fps": (
            "Expensive operation in _process()/_physics_process(). "
            "Use signals instead of polling. "
            "Check for infinite loops in _ready() or _process()."
        ),
        "score_ui": (
            "Label node reference may be null. "
            "Use @onready var label = $HUD/ScoreLabel. "
            "Set label.text = str(score) — not label.text = score (int)."
        ),
        "enemies_spawn": (
            "Check that the enemy scene is preloaded: var EnemyScene = preload(...). "
            "Instantiate with EnemyScene.instantiate() not EnemyScene.new(). "
            "Add to scene tree: add_child(enemy_instance)."
        ),
        "canvas_not_black": (
            "Main scene not set in project.godot. "
            "Verify [application] run/main_scene points to the correct .tscn file. "
            "Alternatively the scene has no visible nodes — add a ColorRect or Sprite2D."
        ),
        "no_console_error": (
            "Read the error message carefully — most GDScript errors are null reference "
            "or type mismatch. Null reference: add null check before property access. "
            "Type mismatch: use int() or str() to cast."
        ),
    },
    "phaser+js": {
        "player_moves": (
            "In create(): this.cursors = this.input.keyboard.createCursorKeys(). "
            "In update(): if (this.cursors.right.isDown) this.player.setVelocityX(200). "
            "Player must have physics body: this.physics.add.sprite(x,y,'player')."
        ),
        "player_can_jump": (
            "if (this.cursors.up.isDown && this.player.body.blocked.down) "
            "  this.player.setVelocityY(-400). "
            "Enable physics: this.physics.world.gravity.y = 300."
        ),
        "enemies_spawn": (
            "Use a Phaser Group: this.enemies = this.physics.add.group(). "
            "Spawn with: this.enemies.create(x, y, 'enemy'). "
            "Add collider: this.physics.add.collider(this.player, this.enemies, ...)."
        ),
        "canvas_not_black": (
            "Check Phaser config: width/height set, parent element exists in HTML. "
            "Ensure preload() loads all textures before create() uses them. "
            "Scene not added to config.scene array."
        ),
        "score_ui": (
            "In create(): this.scoreText = this.add.text(16, 16, 'Score: 0', {...}). "
            "In update or on event: this.scoreText.setText('Score: ' + this.score). "
            "Text is on wrong layer — use setScrollFactor(0) to fix to camera."
        ),
        "fps": (
            "Heavy update() loop. Move one-time setup to create(). "
            "Use Phaser timers (this.time.addEvent) instead of polling in update(). "
            "Texture atlas reduces draw calls significantly."
        ),
        "no_console_error": (
            "Check browser console for the exact error. Common: "
            "texture not found (key mismatch in preload/create), "
            "calling methods on undefined (check object created before use), "
            "missing scene key in config."
        ),
    },
    "pygame": {
        "player_moves": (
            "keys = pygame.key.get_pressed() in the game loop. "
            "if keys[pygame.K_LEFT]: player.rect.x -= speed. "
            "Call pygame.display.flip() after drawing."
        ),
        "canvas_not_black": (
            "screen.fill((0,0,0)) clears correctly but ensure sprites are drawn after. "
            "Call draw methods in correct order: background → sprites → HUD → flip."
        ),
        "fps": (
            "clock.tick(60) must be called every frame. "
            "Avoid loading files inside the game loop. "
            "Use sprite groups for batch drawing."
        ),
    },
}


def build_patch_context(
    session_report: Dict[str, Any],
    game_spec: Dict[str, Any],
    vision_summary: Optional[str] = None,
) -> str:
    """
    Build a targeted patch context string from a session report.
    Injected into the patcher LLM prompt.
    """
    platform = game_spec.get("platform", "phaser+js")
    genre = game_spec.get("genre", "?")
    title = game_spec.get("title", "game")

    summary = session_report.get("summary", {})
    results = session_report.get("results", [])
    all_errors = session_report.get("all_console_errors", [])

    failures = [r for r in results if r.get("status") == "fail"]
    warnings = [r for r in results if r.get("status") == "warn"]

    lines = [
        f"# Game Test Session Report",
        f"Game: {title}  |  Platform: {platform}  |  Genre: {genre}",
        f"Results: {summary.get('passed',0)} passed  "
        f"{summary.get('failed',0)} failed  "
        f"{summary.get('warned',0)} warned  "
        f"/ {summary.get('total',0)} total",
        "",
    ]

    if not failures:
        lines.append("✅ All critical tests passed — only warnings remain.")
        if warnings:
            lines.append("\nWARNINGS (non-critical, fix if possible):")
            for w in warnings:
                lines.append(f"  ⚠️  {w['name']}: {w.get('assertion_detail','')}")
        return "\n".join(lines)

    lines.append("## FAILED TESTS (you MUST fix these)\n")

    hints_used = set()
    for f in failures:
        name = f.get("name", "")
        detail = f.get("assertion_detail", "")
        errors = f.get("console_errors_during", [])
        shot = f.get("screenshot_path")

        lines.append(f"### ❌ {name}")
        lines.append(f"Assertion: {detail}")

        if errors:
            lines.append(f"Console errors during this step:")
            for e in errors[:3]:
                lines.append(f"  → {e}")

        if shot:
            lines.append(f"Screenshot: {shot}")

        # Find matching hint
        hint = _find_hint(name, platform)
        if hint and hint not in hints_used:
            lines.append(f"Root cause hint: {hint}")
            hints_used.add(hint)

        lines.append("")

    if all_errors:
        lines.append("## All console errors across session")
        for e in all_errors[:8]:
            lines.append(f"  → {e}")
        lines.append("")

    if vision_summary:
        lines.append("## Gemini Vision Analysis of game screenshots")
        lines.append(vision_summary)
        lines.append("")

    lines += [
        "## Patch instructions",
        "Fix ONLY the broken mechanics listed above.",
        "Do NOT rewrite files that are not related to the failures.",
        "Be surgical — change the minimum code to make each test pass.",
        "After fixing movement bugs, also verify no new null-reference errors are introduced.",
        "If a test failed due to missing node references, use @onready (Godot) or "
        "check existence before accessing (Phaser/JS).",
    ]

    return "\n".join(lines)


def _find_hint(test_name: str, platform: str) -> Optional[str]:
    """Find the best root-cause hint for a test name and platform."""
    hints = _ROOT_CAUSE_HINTS.get(platform, {})
    name_lower = test_name.lower()

    # Match by keyword
    keyword_map = {
        "move": "player_moves",
        "walk": "player_moves",
        "run": "player_moves",
        "jump": "player_can_jump",
        "gravity": "gravity",
        "fps": "fps",
        "frame": "fps",
        "score": "score_ui",
        "text": "score_ui",
        "label": "score_ui",
        "enemy": "enemies_spawn",
        "spawn": "enemies_spawn",
        "black": "canvas_not_black",
        "render": "canvas_not_black",
        "load": "canvas_not_black",
        "error": "no_console_error",
        "crash": "no_console_error",
    }

    for keyword, hint_key in keyword_map.items():
        if keyword in name_lower and hint_key in hints:
            return hints[hint_key]

    return None


def build_roblox_patch_context(
    testez_results: Optional[str],
    game_spec: Dict[str, Any],
) -> str:
    """Build patch context specifically for Roblox TestEZ results."""
    title = game_spec.get("title", "game")
    lines = [
        f"# Roblox TestEZ Results — {title}",
        "",
    ]
    if testez_results:
        lines.append("## TestEZ Output")
        lines.append(testez_results)
        lines.append("")
        lines.append("Fix all FAILED tests. Do not break passing tests.")
        lines.append("Common Roblox issues: task.wait() not wait(), "
                     "task.spawn() not spawn(), "
                     "ModuleScript require paths, "
                     "DataStore BindToClose pattern, "
                     "RemoteEvent defined in ReplicatedStorage/Remotes/.")
    else:
        lines.append("TestEZ did not run — verify TestEZ is installed "
                     "and the test file is in ServerScriptService.")
    return "\n".join(lines)

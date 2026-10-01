"""Godot assembler: scenes are promoted and instantiated, autoloads registered, and a second
assembly of the same tree changes nothing (it used to re-pack its own output)."""
import hashlib
from pathlib import Path

from core import godot_wirer as W


def _write(p: Path, text: str) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8")


def _project(tmp_path: Path) -> Path:
    u = tmp_path / "units"
    _write(u / "project_scaffold" / "project.godot",
           '[application]\nconfig/name="x"\n\n[autoload]\n\nInputConfig="*res://scripts/input_config.gd"\n')
    _write(u / "project_scaffold" / "scripts" / "input_config.gd", "extends Node\nfunc _ready():\n\tpass\n")
    # scene lives next to its script, not under scenes/ (the layout Lantern Hopper used)
    _write(u / "hud" / "systems" / "hud" / "hud.gd",
           "extends CanvasLayer\nclass_name Hud\nfunc _process(_d):\n\tpass\n")
    _write(u / "hud" / "systems" / "hud" / "hud.tscn",
           '[gd_scene load_steps=2 format=3]\n\n'
           '[ext_resource type="Script" path="res://systems/hud/hud.gd" id="1_h"]\n\n'
           '[node name="Hud" type="CanvasLayer"]\nscript = ExtResource("1_h")\n\n'
           '[node name="Label" type="Label" parent="."]\n')
    _write(u / "project.godot", '[application]\nconfig/name="x"\nrun/main_scene="res://Main.tscn"\n')
    return u


def _tree_hash(root: Path) -> str:
    h = hashlib.sha1()
    for p in sorted(root.rglob("*")):
        if p.is_file() and ".godot" not in p.parts:
            h.update(p.relative_to(root).as_posix().encode())
            h.update(p.read_bytes())
    return h.hexdigest()


def test_scene_is_promoted_rewritten_and_instantiated(tmp_path):
    u = _project(tmp_path)
    assert W.assemble_godot(u, "godot+gdscript")["status"] == "WIRED"
    scene = (u / "scenes" / "hud.tscn").read_text()
    assert 'path="res://scripts/hud/hud.gd"' in scene          # script ref follows the flat pack
    root = (u / "game_root.gd").read_text()
    assert "_load_scene('res://scenes/hud.tscn', 'hud')" in root  # the scene, not a bare script.new()
    assert "CanvasLayer.new()" in root                             # UI gets a viewport-sized parent
    assert "game_root.gd" in (u / "Main.tscn").read_text()


def test_units_autoloads_reach_the_root_project(tmp_path):
    u = _project(tmp_path)
    W.assemble_godot(u, "godot+gdscript")
    proj = (u / "project.godot").read_text()
    assert "[autoload]" in proj and 'InputConfig="*res://scripts/project_scaffold/input_config.gd"' in proj
    assert "config/autoload/" not in proj                        # the line Godot 4 never read


def test_second_assembly_is_a_no_op(tmp_path):
    u = _project(tmp_path)
    W.assemble_godot(u, "godot+gdscript")
    first = _tree_hash(u)
    W.assemble_godot(u, "godot+gdscript")
    assert _tree_hash(u) == first
    assert not (u / "scripts" / "scripts").exists()


def test_unit_source_trees_are_hidden_from_godot(tmp_path):
    u = _project(tmp_path)
    W.assemble_godot(u, "godot+gdscript")
    assert (u / "hud" / ".gdignore").is_file()
    assert not (u / "scripts" / ".gdignore").exists()


def test_play_errors_are_attributed_to_the_owning_units(tmp_path):
    from types import SimpleNamespace
    from conductor.service import ConductorService as C
    u = tmp_path / "units"
    _write(u / "player_controller" / "systems" / "p" / "player.tscn", "[gd_scene]\n")
    plan = SimpleNamespace(units=[SimpleNamespace(id=i) for i in
                                  ("player_controller", "hud_system", "level_system", "ui_flow_system", "integration_pass")])
    text = ("Node not found: \"Root/Hearts\" (relative to \"/root/Main/Game/hud_system/hud\")\n"
            "GameRoot: missing world scene 'res://scenes/level_01.tscn'\n"
            "res://scenes/player.tscn:13 - Parse Error\n"
            "GameRoot: missing UI scene 'res://scenes/end_screen.tscn'")
    owners = C._godot_owner_units(u, plan, text)
    assert {"hud_system", "level_system", "player_controller", "integration_pass"} <= set(owners)


def test_scene_path_kept_in_a_string_constant_is_rewritten(tmp_path):
    u = _project(tmp_path)
    _write(u / "spawner" / "scripts" / "spawner.gd",
           'extends Node\nconst METEOR := "res://scenes/meteors/hud.tscn"\n'
           'func _process(_d):\n\tvar s = load(METEOR)\n')
    W.assemble_godot(u, "godot+gdscript")
    assert 'const METEOR := "res://scenes/hud.tscn"' in (u / "scripts" / "spawner" / "spawner.gd").read_text()


def test_existing_typed_const_is_not_injected_twice(tmp_path):
    u = _project(tmp_path)
    _write(u / "signals" / "scripts" / "signal_map.gd", "extends Node\nclass_name SignalMap\nfunc go():\n\tpass\n")
    _write(u / "root" / "scripts" / "game_root.gd",
           'extends Node2D\nconst SignalMap := preload("res://scripts/signals/signal_map.gd")\n'
           'func _process(_d):\n\tSignalMap.new().go()\n')
    W.assemble_godot(u, "godot+gdscript")
    W.assemble_godot(u, "godot+gdscript")
    src = (u / "scripts" / "root" / "game_root.gd").read_text()
    assert src.count("const SignalMap") == 1


def test_gif_textures_are_converted_and_references_follow(tmp_path):
    import base64
    import shutil
    import pytest
    if not shutil.which("node"):
        pytest.skip("needs node + playwright")
    gif = base64.b64decode("R0lGODlhAQABAIAAAAUEBAAAACwAAAAAAQABAAACAkQBADs=")   # 1x1 GIF
    u = _project(tmp_path)
    (u / "assets" / "sprites").mkdir(parents=True)
    (u / "assets" / "sprites" / "Walk_1.gif").write_bytes(gif)
    _write(u / "player" / "scenes" / "player.tscn",
           '[gd_scene load_steps=2 format=3]\n\n[ext_resource type="Texture2D" path="res://assets/sprites/Walk_1.gif" id="1_t"]\n\n'
           '[node name="Player" type="Sprite2D"]\ntexture = ExtResource("1_t")\n')
    W.assemble_godot(u, "godot+gdscript")
    if not (u / "assets" / "sprites" / "Walk_1.png").is_file():
        pytest.skip("playwright/chromium unavailable in this environment")
    assert 'path="res://assets/sprites/Walk_1.png"' in (u / "scenes" / "player.tscn").read_text()


def test_one_script_that_roots_two_scenes_gets_both_and_end_screens_start_hidden(tmp_path):
    u = _project(tmp_path)
    _write(u / "ui" / "scripts" / "menu.gd", "extends Control\nfunc _process(_d):\n\tpass\n")
    for name in ("main_menu", "game_over"):
        _write(u / "ui" / "scenes" / f"{name}.tscn",
               '[gd_scene load_steps=2 format=3]\n\n'
               '[ext_resource type="Script" path="res://scripts/menu.gd" id="1_m"]\n\n'
               f'[node name="{name}" type="Control"]\nscript = ExtResource("1_m")\n')
    W.assemble_godot(u, "godot+gdscript")
    root = (u / "game_root.gd").read_text()
    assert "res://scenes/main_menu.tscn" in root and "res://scenes/game_over.tscn" in root
    assert "'game_over', 'gameover', 'victory'" in root            # end screens are hidden by name


def test_assembly_installs_probe_autoload_and_it_lints_clean(tmp_path):
    from core import godot_scenes as gs
    units = tmp_path / "integration_pass"
    (units / "scripts").mkdir(parents=True)
    (units / "project.godot").write_text('[application]\nconfig/name="x"\n\n[display]\n\nwindow/size/viewport_width=960\n')
    W.register_autoloads(units)
    text = (units / "project.godot").read_text()
    assert 'ProsperProbe="*res://scripts/_prosper/prosper_probe.gd"' in text
    assert (units / "scripts/_prosper/prosper_probe.gd").is_file()
    assert gs.lint_autoloads(units) == {}
    before = text
    W.register_autoloads(units)
    assert (units / "project.godot").read_text() == before


def _mini_units(tmp_path):
    units = tmp_path / "integration_pass"
    (units / "player" / "scripts").mkdir(parents=True)
    (units / "player" / "scripts" / "player.gd").write_text("extends CharacterBody3D\nfunc _physics_process(d):\n\tmove_and_slide()\n")
    (units / "project.godot").write_text('[application]\nconfig/name="x"\nrun/main_scene="res://Main.tscn"\n\n[display]\n\nwindow/size/viewport_width=960\n')
    (units / "main.gd").write_text("extends Node\n")
    return units


def test_3d_assembly_uses_node3d_root_default_view_and_3d_fallback_game(tmp_path):
    from core import godot_scenes as gs
    units = _mini_units(tmp_path)
    req = {"main_menu": "player", "game": "player", "game_over": "player"}
    rep = W.assemble_godot(units, "godot", required_scenes=req, dimension="3d")
    assert rep["status"] == "WIRED" and rep["dimension"] == "3d"
    root = (units / "game_root.gd").read_text()
    assert root.startswith("extends Node3D") and "Node2D.new()" not in root
    assert "_ensure_3d_view" in root and "Camera3D.new()" in root and "DirectionalLight3D.new()" in root
    assert 'type="Node3D"' in (units / "Main.tscn").read_text()
    assert 'type="Node3D"' in (units / "scenes" / "game.tscn").read_text()
    assert gs.lint_tree(units) == {}


def test_2d_assembly_is_unchanged(tmp_path):
    units = _mini_units(tmp_path)
    (units / "player" / "scripts" / "player.gd").write_text("extends CharacterBody2D\nfunc _physics_process(d):\n\tmove_and_slide()\n")
    rep = W.assemble_godot(units, "godot", required_scenes={"game": "player"})
    root = (units / "game_root.gd").read_text()
    assert rep["dimension"] == "2d" and root.startswith("extends Node2D") and "_ensure_3d_view" not in root
    assert 'type="Node2D"' in (units / "scenes" / "game.tscn").read_text()


def test_autoload_scripts_are_not_instantiated_a_second_time(tmp_path):
    units = _mini_units(tmp_path)
    (units / "bus" / "scripts").mkdir(parents=True)
    (units / "bus" / "scripts" / "events.gd").write_text("extends Node\nsignal done\n")
    (units / "bus" / "project.godot").write_text('[autoload]\nEvents="*res://scripts/bus/events.gd"\n')
    W.assemble_godot(units, "godot", required_scenes={"game": "player"}, dimension="3d")
    root = (units / "game_root.gd").read_text()
    assert 'Events="*res://scripts/bus/events.gd"' in (units / "project.godot").read_text()
    assert "scripts/bus/events.gd" not in root            # the autoload is the one instance
    assert "scripts/player/player.gd" in root


def test_input_action_declared_with_no_events_gets_default_keys(tmp_path):
    (tmp_path / "scripts" / "u").mkdir(parents=True)
    (tmp_path / "scripts" / "u" / "p.gd").write_text(
        'extends CharacterBody3D\nfunc _physics_process(d):\n\tif Input.is_action_pressed("move_forward"): pass\n')
    (tmp_path / "project.godot").write_text(
        '[application]\nconfig/name="x"\n\n[input]\n\nmove_forward={"deadzone":0.5,"events":[]}\n')
    W._ensure_input_map(tmp_path)
    out = (tmp_path / "project.godot").read_text()
    line = [l for l in out.splitlines() if l.startswith("move_forward=")][0]
    assert '"events":[]' not in line and "InputEventKey" in line

"""Scene ownership, linting and fallbacks for assembled Godot games."""
from pathlib import Path
from types import SimpleNamespace as NS

from core import godot_scenes as S
from core import godot_wirer as W

UNITS = [NS(id="player_controller"), NS(id="ui_flow_system"), NS(id="integration_pass")]


def _write(p: Path, text: str) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8")


def test_manifest_assigns_one_owner_per_scene():
    m = S.manifest(UNITS, {"boot": "main_menu"})
    assert m == {"main_menu": "ui_flow_system", "game": "integration_pass", "game_over": "ui_flow_system"}


def test_manifest_without_ui_unit_falls_back_to_integration():
    m = S.manifest([NS(id="player"), NS(id="integration_pass")])
    assert set(m.values()) == {"integration_pass"}


def test_prompt_block_tells_the_owner_what_to_ship():
    m = S.manifest(UNITS)
    mine = S.prompt_block("integration_pass", m)
    assert "YOU MUST SHIP: `game.tscn`" in mine and "do NOT instance them" in mine
    assert "YOU MUST SHIP" not in S.prompt_block("player_controller", m)
    assert "parent=\".\"" in S.prompt_block("player_controller", m)


def test_lint_flags_missing_parent_undeclared_parent_and_resources(tmp_path):
    text = ('[gd_scene format=3]\n[ext_resource type="Script" path="res://nope.gd" id="1"]\n'
            '[node name="Root" type="Control"]\nscript = ExtResource("2")\n'
            '[node name="A" type="Label"]\n[node name="B" type="Label" parent="Z"]\n')
    bad = "\n".join(S.lint_scene(text, tmp_path))
    assert "res://nope.gd does not exist" in bad and "'A' has no parent" in bad
    assert 'parent="Z"' in bad and 'ExtResource("2") is used but never declared' in bad


def test_lint_accepts_a_valid_scene_with_groups_and_nesting(tmp_path):
    text = ('[gd_scene format=3]\n[node name="Root" type="Node2D"]\n'
            '[node name="A" type="Node2D" parent="." groups=["enemy"]]\n'
            '[node name="B" type="Sprite2D" parent="A"]\n')
    assert S.lint_scene(text, tmp_path) == []


def test_fix_scene_adds_root_parent_and_is_idempotent():
    text = '[gd_scene format=3]\n[node name="R" type="Node2D"]\n[node name="A" type="Label"]\n'
    once = S.fix_scene(text)
    assert '[node name="A" type="Label" parent="."]' in once
    assert S.fix_scene(once) == once


def test_fallbacks_are_written_marked_and_replaced_by_the_owner(tmp_path):
    made = S.ensure_required_scenes(tmp_path, S.manifest(UNITS))
    assert set(made) == {"main_menu", "game", "game_over"}
    assert S.lint_tree(tmp_path) == {}
    assert (tmp_path / "scripts" / "_fallback" / "main_menu.gd").is_file()
    # next round: the stand-ins are dropped, then reported again if still unshipped
    assert S.drop_fallbacks(tmp_path) == 3
    assert set(S.ensure_required_scenes(tmp_path, S.manifest(UNITS))) == {"main_menu", "game", "game_over"}


def _project(tmp_path: Path) -> Path:
    u = tmp_path / "units"
    _write(u / "project.godot", '[application]\nconfig/name="x"\nrun/main_scene="res://Main.tscn"\n')
    _write(u / "player" / "player.gd", "extends Node2D\nfunc _process(_d):\n\tpass\n")
    return u


def test_assembly_synthesizes_missing_scenes_and_mounts_them(tmp_path):
    u = _project(tmp_path)
    req = S.manifest(UNITS)
    rep = W.assemble_godot(u, "godot+gdscript", required_scenes=req)
    assert rep["status"] == "WIRED"
    assert set(rep["scenes_synthesized"]) == set(req)
    root = (u / "game_root.gd").read_text()
    assert "res://scenes/main_menu.tscn" in root and "res://scenes/game.tscn" in root
    assert "move_child" in root


def test_integration_units_game_scene_is_promoted_and_beats_the_fallback(tmp_path):
    u = _project(tmp_path)
    _write(u / "integration_pass" / "scenes" / "game.tscn",
           '[gd_scene format=3]\n[node name="World" type="Node2D"]\n[node name="Floor" type="Node2D"]\n')
    req = S.manifest(UNITS)
    W.assemble_godot(u, "godot+gdscript", required_scenes=req)
    text = (u / "scenes" / "game.tscn").read_text()
    assert 'name="World"' in text and S.FALLBACK_MARK not in text
    assert 'parent="."' in text                       # the missing parent was repaired


def test_regenerated_scene_replaces_the_copy_promoted_last_round(tmp_path):
    u = _project(tmp_path)
    _write(u / "ui_flow_system" / "scenes" / "main_menu.tscn", '[gd_scene format=3]\n[node name="Old" type="Control"]\n')
    req = S.manifest(UNITS)
    W.assemble_godot(u, "godot+gdscript", required_scenes=req)
    _write(u / "ui_flow_system" / "scenes" / "main_menu.tscn", '[gd_scene format=3]\n[node name="New" type="Control"]\n')
    W.assemble_godot(u, "godot+gdscript", required_scenes=req)
    assert 'name="New"' in (u / "scenes" / "main_menu.tscn").read_text()


# ── script-level contracts: undeclared singletons, script/node type mismatch ──

def _proj(tmp_path, scripts, autoloads=""):
    for rel, body in scripts.items():
        p = tmp_path / "scripts" / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(body)
    (tmp_path / "project.godot").write_text(f"[application]\nconfig/name=\"x\"\n{autoloads}")
    return tmp_path


def test_autoload_lint_flags_undefined_singleton(tmp_path):
    d = _proj(tmp_path, {"ui/menu.gd": "extends Control\nfunc go():\n\tGameState.reset()\n\tInput.is_action_pressed('a')\n"})
    assert S.lint_autoloads(d) == {"scripts/ui/menu.gd": ["GameState"]}


def test_autoload_lint_accepts_defined_names(tmp_path):
    d = _proj(tmp_path, {
        "core/state.gd": "class_name GameState\nextends Node\nvar score = 0\n",
        "ui/menu.gd": ("extends Control\nconst Hud = preload('res://scripts/ui/hud.gd')\n"
                       "enum Mode {A}\nfunc go(Bus):\n\tGameState.score = 1\n\tEvents.fire()\n"
                       "\tHud.new()\n\tMode.A\n\tBus.x()\n\t# Ghost.x()\n\tprint('Ghost.x')\n"),
    }, autoloads='[autoload]\nEvents="*res://scripts/core/events.gd"\n')
    assert S.lint_autoloads(d) == {}


def test_scene_type_lint_flags_canvaslayer_script_on_control(tmp_path):
    d = _proj(tmp_path, {"hud/hud.gd": "extends CanvasLayer\n"})
    tscn = ('[gd_scene load_steps=2 format=3]\n[ext_resource type="Script" path="res://scripts/hud/hud.gd" id="1"]\n'
            '[node name="Root" type="Node2D"]\n[node name="Hud" type="Control" parent="."]\nscript = ExtResource("1")\n')
    out = S.lint_scene_types(tscn, d)
    assert len(out) == 1 and "Hud" in out[0] and "extends CanvasLayer" in out[0]


def test_scene_type_lint_accepts_compatible_and_class_name_chains(tmp_path):
    d = _proj(tmp_path, {"p/base.gd": "class_name Base\nextends CharacterBody2D\n",
                         "p/player.gd": "extends Base\n"})
    tscn = ('[gd_scene load_steps=2 format=3]\n[ext_resource type="Script" path="res://scripts/p/player.gd" id="1"]\n'
            '[node name="Player" type="CharacterBody2D"]\nscript = ExtResource("1")\n')
    assert S.lint_scene_types(tscn, d) == []
    tscn = tscn.replace("CharacterBody2D\"", "Node2D\"")
    assert len(S.lint_scene_types(tscn, d)) == 1


def test_godot3_lint_flags_old_syntax_and_spares_godot4(tmp_path):
    bad = ("extends KinematicBody2D\nexport var speed = 5\nonready var a = $A\nremote func hit():\n\tpass\n"
           "func f():\n\tyield(get_tree(), 'idle_frame')\n\tbutton.connect(\"pressed\", self, \"_on\")\n"
           "\tvar p = NetworkedMultiplayerENet.new()\n")
    good = ("extends CharacterBody3D\n@export var speed := 5\n@onready var a = $A\n@rpc\nfunc hit():\n\tpass\n"
            "func f():\n\tawait get_tree().process_frame\n\tbutton.pressed.connect(_on)\n")
    d = _proj(tmp_path, {"p/bad.gd": bad, "p/good.gd": good, "_prosper/x.gd": bad})
    out = S.lint_godot3(d)
    assert list(out) == ["scripts/p/bad.gd"]
    assert len(out["scripts/p/bad.gd"]) >= 6


def test_engine_constant_lint_names_the_real_member(tmp_path):
    bad = ("extends Node3D\nfunc f(e: Environment):\n\te.tonemap_mode = Environment.TONE_MAP_ACES\n"
           "\tInput.mouse_mode = Input.MOUSE_MODE_CAPTURED\n\tvar z = Environment.NOPE_NOT_REAL\n")
    good = "extends Node3D\nfunc f(e: Environment):\n\te.tonemap_mode = Environment.TONE_MAPPER_ACES\n"
    d = _proj(tmp_path, {"p/bad.gd": bad, "p/good.gd": good})
    out = S.lint_godot3(d)
    assert list(out) == ["scripts/p/bad.gd"]
    msgs = " ".join(out["scripts/p/bad.gd"])
    assert "Environment.TONE_MAP_ACES" in msgs and "Environment.TONE_MAPPER_ACES" in msgs
    assert "MOUSE_MODE_CAPTURED" not in msgs


def test_type_and_const_lint(tmp_path):
    bad = ("extends Node3D\nconst ALLOWED = [Constants.A, make_thing()]\nconst OK = [1, Vector2(1, 2), preload(\"res://a.tscn\")]\n"
           "var m: ProcessParticleMaterial\nvar q := PoolVector3Array()\nfunc f(a: Node3D) -> Variant:\n\treturn null\n")
    good = "class_name Thing\nextends Node3D\nconst OK = [1, Vector2(1, 2)]\nvar m: ParticleProcessMaterial\nvar t: Thing\n"
    d = _proj(tmp_path, {"p/bad.gd": bad, "p/good.gd": good})
    (d / "project.godot").write_text("[autoload]\nConstants=\"*res://scripts/p/c.gd\"\n")
    out = S.lint_types_and_consts(d)
    assert list(out) == ["scripts/p/bad.gd"]
    msgs = " ".join(out["scripts/p/bad.gd"])
    assert "ProcessParticleMaterial" in msgs and "ParticleProcessMaterial" in msgs
    assert "const ALLOWED" in msgs and "const OK" not in msgs
    assert "Variant" not in msgs and "Node3D" not in msgs


def test_scene_type_lint_flags_godot3_names():
    from core.godot_scenes import lint_scene
    tscn = ('[gd_scene format=3]\n\n[sub_resource type="OmniLight" id="1"]\n\n'
            '[node name="Root" type="Node3D"]\n[node name="L" type="OmniLight" parent="."]\n'
            '[node name="M" type="Node3D" parent="."]\n')
    probs = lint_scene(tscn)
    assert any("OmniLight" in p and "OmniLight3D" in p for p in probs)
    assert not any('type="Node3D"' in p for p in probs)


def test_alias_hint_for_invented_light_name():
    from core.godot_scenes import _closest_class, _api_members
    assert _closest_class("PointLight3D", set(_api_members())) == "OmniLight3D"
    assert _closest_class("KinematicBody3D", set(_api_members())) == "CharacterBody3D"


def test_res_prefix_is_stripped_from_unit_paths():
    from conductor.builder import _validated_unit_rel as v
    assert v("res://scripts/arena/A.gd") == "scripts/arena/A.gd"
    assert v("res:/scripts/a.gd") == "scripts/a.gd"
    assert v("../x") is None and v("a b.py") is None


def test_carry_key_treats_prefix_variants_as_one_module():
    from conductor.builder import _carry_key as k
    u = "player_controller"
    keys = {k(u, p) for p in ("systems/player_controller/constants.ts", "player_controller/constants.ts",
                              "constants.ts", "res://systems/player_controller/constants.ts")}
    assert keys == {"constants.ts"}
    assert k(u, "systems/player_controller/sub/a.ts") != k(u, "systems/player_controller/a.ts")


def test_undefined_signal_bus_is_synthesized_and_registered(tmp_path):
    from core import godot_scenes as gs
    from core.godot_wirer import register_autoloads
    units = tmp_path
    (units / "project.godot").write_text('config_version=5\n\n[application]\nconfig/name="x"\n\n[display]\nwindow/size/viewport_width=480\n')
    s = units / "scripts" / "hud"
    s.mkdir(parents=True)
    (s / "hud.gd").write_text(
        "extends Node\n"
        "func _ready():\n"
        "\tSignalBus.score_changed.connect(_on_score)\n"
        "\tSignalBus.player_died.connect(func(): pass)\n"
        "func _on_score(v): pass\n")
    (s / "game.gd").write_text(
        "extends Node\n"
        "func hit():\n"
        "\tSignalBus.score_changed.emit(10, Vector2(1, 2))\n"
        "\tSignalBus.player_died.emit()\n"
        "\tSignalBus.emit_signal(\"wave_started\", 3)\n")
    assert "SignalBus" in {n for v in gs.lint_autoloads(units).values() for n in v}
    made = gs.synthesize_signal_buses(units)
    assert made == {"SignalBus": "res://scripts/_prosper/bus_SignalBus.gd"}
    body = (units / "scripts" / "_prosper" / "bus_SignalBus.gd").read_text()
    assert "signal score_changed(a0, a1)" in body and "signal player_died\n" in body and "signal wave_started(a0)" in body
    register_autoloads(units)
    assert 'SignalBus="*res://scripts/_prosper/bus_SignalBus.gd"' in (units / "project.godot").read_text()
    assert not gs.lint_autoloads(units)


def test_raycast_result_alias_points_to_dictionary():
    from core.godot_scenes import _closest_class, _api_members
    assert _closest_class("PhysicsRayQueryResult3D", set(_api_members())) == "Dictionary"
    assert _closest_class("ParticleMaterial", set(_api_members())) == "ParticleProcessMaterial"


def test_threejs_geometry_names_map_to_godot_meshes():
    from core.godot_scenes import _closest_class, _api_members
    api = set(_api_members())
    assert _closest_class("IcosahedronMesh", api) == "SphereMesh"
    assert _closest_class("BoxGeometry", api) == "BoxMesh"
    assert _closest_class("ConeMesh", api) == "CylinderMesh"


def test_existing_bus_script_gets_the_signals_other_units_use(tmp_path):
    from core import godot_scenes as gs
    units = tmp_path
    (units / "project.godot").write_text('config_version=5\n\n[autoload]\n\nEvents="*res://scripts/core/events.gd"\n')
    core = units / "scripts" / "core"
    core.mkdir(parents=True)
    (core / "events.gd").write_text("extends Node\nsignal score_changed(v)\nvar shake_cache = 1\n")
    other = units / "scripts" / "ui"
    other.mkdir(parents=True)
    (other / "hud.gd").write_text(
        "extends Node\nfunc _ready():\n\tEvents.score_changed.connect(_s)\n\tEvents.shake_requested.connect(_k)\n"
        "func hit():\n\tEvents.shake_requested.emit(0.3, 2)\n\tEvents.shake_cache.emit()\n")
    added = gs.complete_signal_buses(units)
    body = (core / "events.gd").read_text()
    assert added == {"scripts/core/events.gd": ["shake_requested"]}
    assert "signal shake_requested(a0, a1)" in body and body.count("signal score_changed") == 1
    assert gs.complete_signal_buses(units) == {}   # idempotent


def test_unknown_type_points_at_the_project_class_it_resembles(tmp_path):
    from core import godot_scenes as gs
    (tmp_path / "project.godot").write_text("config_version=5\n")
    s = tmp_path / "scripts" / "core"
    s.mkdir(parents=True)
    (s / "events.gd").write_text("extends Node\nclass_name Events\nsignal a\n")
    (s / "root.gd").write_text("extends Node\nvar bus: GameEvents\nvar x: OmniLight3D\nvar y: PointLight3D\n")
    msg = " ".join(gs.lint_types_and_consts(tmp_path)["scripts/core/root.gd"])
    assert "this project defines `Events`" in msg and "GameEvents" in msg
    assert "did you mean OmniLight3D" in msg and "OmniLight3D" in msg.split("PointLight3D")[1]


def test_probe_never_reads_meta_with_a_null_default():
    from pathlib import Path
    import re
    src = (Path(__file__).parent.parent / "core" / "godot_templates" / "prosper_probe.gd").read_text()
    code = "\n".join(l for l in src.splitlines() if not l.strip().startswith("#"))
    assert not re.search(r"get_meta\([^)]*,\s*null\s*\)", code)


def test_scene_lint_flags_a_resource_used_before_its_declaration():
    from core.godot_scenes import lint_scene
    bad = ('[gd_scene format=3]\n\n[node name="Root" type="Node3D"]\nmesh = SubResource("m")\n\n'
           '[sub_resource type="BoxMesh" id="m"]\n')
    good = ('[gd_scene format=3]\n\n[sub_resource type="BoxMesh" id="m"]\n\n'
            '[node name="Root" type="MeshInstance3D"]\nmesh = SubResource("m")\n')
    assert any("used before it is declared" in p for p in lint_scene(bad))
    assert not any("used before it is declared" in p for p in lint_scene(good))


def test_wirer_provides_a_default_icon(tmp_path):
    from core.godot_wirer import _ensure_icon
    _ensure_icon(tmp_path)
    assert (tmp_path / "icon.svg").read_text().startswith("<svg")
    (tmp_path / "icon.svg").write_text("<svg>mine</svg>")
    _ensure_icon(tmp_path)
    assert (tmp_path / "icon.svg").read_text() == "<svg>mine</svg>"


def test_input_map_registers_every_action_the_scripts_use(tmp_path):
    from core.godot_wirer import _ensure_input_map
    (tmp_path / "project.godot").write_text('config_version=5\n\n[input]\n\nmove_left={"deadzone":0.5,"events":[]}\n')
    s = tmp_path / "scripts" / "game"
    s.mkdir(parents=True)
    (s / "p.gd").write_text(
        "extends Node\nfunc _process(d):\n"
        "\tif Input.is_action_just_pressed(\"jump\"): pass\n"
        "\tif Input.is_action_pressed(\"fire\"): pass\n"
        "\tvar v = Input.get_vector(\"strafe_l\", \"strafe_r\", \"fwd\", \"back\")\n"
        "\tif Input.is_action_pressed(\"ui_accept\"): pass\n")
    _ensure_input_map(tmp_path)
    proj = (tmp_path / "project.godot").read_text()
    for a in ("jump", "fire", "strafe_l", "strafe_r", "fwd", "back", "move_right", "pause"):
        assert f"\n{a}=" in proj, a
    assert "ui_accept=" not in proj and proj.count("\nmove_left=") == 1
    before = proj
    _ensure_input_map(tmp_path)
    assert (tmp_path / "project.godot").read_text() == before


def test_scene_contract_assigns_the_game_flow():
    from core import godot_scenes as gs
    req = {"main_menu": "ui_system", "game": "integration_pass", "game_over": "ui_system"}
    game = gs.prompt_block("integration_pass", req)
    menu = gs.prompt_block("ui_system", req)
    assert "must NOT build a menu" in game and "change_scene_to_file" not in game
    assert "change_scene_to_file(\"res://scenes/game.tscn\")" in menu


def test_untyped_inference_is_relaxed_but_casts_are_kept(tmp_path):
    from core import godot_scenes as gs
    d = tmp_path / "scripts" / "u"
    d.mkdir(parents=True)
    (d / "g.gd").write_text(
        'extends Node\n'
        'func f():\n'
        '\tvar p := preload("res://scripts/u/p.gd").new()\n'
        '\tvar e := enemy_scene.instantiate()\n'
        '\tvar n := get_tree().get_first_node_in_group("player") as Node3D\n'
        '\tvar h := $Hud/Label\n'
        '\tvar ok := 5\n'
        '\tvar count := DRONES[wave - 1]\n'
        '\tvar dir := (a.global_position - b.global_position).normalized()\n')
    assert gs.relax_untyped_inference(tmp_path) == ["g.gd"]
    body = (d / "g.gd").read_text()
    assert 'var p = preload("res://scripts/u/p.gd").new()' in body
    assert "var e = enemy_scene.instantiate()" in body
    assert 'var n := get_tree().get_first_node_in_group("player") as Node3D' in body
    assert "var h = $Hud/Label" in body
    assert "var ok = 5" in body
    assert "var count = DRONES[wave - 1]" in body
    assert "var dir = (a.global_position - b.global_position).normalized()" in body


def test_resources_are_declared_above_their_first_use():
    from core import godot_scenes as gs
    bad = (
        '[gd_scene load_steps=4 format=3]\n\n'
        '[node name="Game" type="Node3D"]\n\n'
        '[node name="Mesh" type="MeshInstance3D" parent="."]\n'
        'mesh = SubResource("2")\n\n'
        '[sub_resource type="BoxMesh" id="2"]\n'
        'material = SubResource("1")\n\n'
        '[sub_resource type="StandardMaterial3D" id="1"]\n'
        'albedo_color = Color(1, 0, 0, 1)\n')
    assert gs.lint_scene(bad)
    fixed = gs.fix_scene(bad)
    assert not [p for p in gs.lint_scene(fixed) if "before it is declared" in p]
    assert fixed.index('id="1"') < fixed.index('id="2"') < fixed.index('[node name="Game"')


def test_node_type_is_widened_to_the_class_its_script_extends(tmp_path):
    from core import godot_scenes as gs
    (tmp_path / "scripts" / "u").mkdir(parents=True)
    (tmp_path / "scripts" / "u" / "game.gd").write_text("extends Node3D\n")
    (tmp_path / "scenes").mkdir()
    scene = ('[gd_scene load_steps=2 format=3]\n\n'
             '[ext_resource type="Script" path="res://scripts/u/game.gd" id="1"]\n\n'
             '[node name="Arena" type="Node"]\n'
             'script = ExtResource("1")\n')
    (tmp_path / "scenes" / "game.tscn").write_text(scene)
    assert gs.lint_scene_types(scene, tmp_path)
    assert gs.fix_tree(tmp_path) == 1
    fixed = (tmp_path / "scenes" / "game.tscn").read_text()
    assert 'type="Node3D"' in fixed
    assert not gs.lint_scene_types(fixed, tmp_path)


def test_node_script_called_through_its_class_name_becomes_an_autoload(tmp_path):
    from core import godot_scenes as gs
    d = tmp_path / "scripts" / "core"
    d.mkdir(parents=True)
    (d / "game_manager.gd").write_text("class_name GameManager\nextends Node\nvar enemies = 0\nfunc register_enemy(e):\n\tenemies += 1\n")
    (d / "drone.gd").write_text("extends Node3D\nfunc _ready():\n\tGameManager.register_enemy(self)\n")
    (tmp_path / "project.godot").write_text("[application]\nconfig/name=\"x\"\n")
    got = gs.promote_singleton_classes(tmp_path)
    assert got == {"GameManager": "res://scripts/core/game_manager.gd"}
    assert "class_name" not in (d / "game_manager.gd").read_text()
    assert gs.promote_singleton_classes(tmp_path) == {}          # second run changes nothing
    assert gs.promoted_singletons(tmp_path) == got


def test_a_class_that_is_instantiated_or_used_as_a_type_is_not_promoted(tmp_path):
    from core import godot_scenes as gs
    d = tmp_path / "scripts" / "core"
    d.mkdir(parents=True)
    (d / "bolt.gd").write_text("class_name Bolt\nextends Node3D\nfunc fire():\n\tpass\n")
    (d / "gun.gd").write_text("extends Node3D\nfunc _ready():\n\tvar b = Bolt.new()\n\tBolt.fire()\n")
    (tmp_path / "project.godot").write_text("[application]\nconfig/name=\"x\"\n")
    assert gs.promote_singleton_classes(tmp_path) == {}


def test_a_class_that_uses_its_own_name_as_a_type_is_not_promoted(tmp_path):
    from core import godot_scenes as gs
    d = tmp_path / "scripts" / "core"
    d.mkdir(parents=True)
    (d / "game_events.gd").write_text(
        "class_name GameEvents\nextends Node\nfunc add_score(n):\n\tpass\nfunc merge(other: GameEvents):\n\tpass\n")
    (d / "drone.gd").write_text("extends Node3D\nfunc _ready():\n\tGameEvents.add_score(1)\n")
    (tmp_path / "project.godot").write_text("[application]\nconfig/name=\"x\"\n")
    assert gs.promote_singleton_classes(tmp_path) == {}
    assert "class_name GameEvents" in (d / "game_events.gd").read_text()


def test_a_script_gets_the_class_name_its_filename_implies_when_others_use_it_as_a_global(tmp_path):
    from core import godot_scenes as gs
    d = tmp_path / "scripts" / "core"
    d.mkdir(parents=True)
    (d / "fx.gd").write_text("extends Node\nfunc spawn(p):\n\tpass\n")
    (d / "player.gd").write_text("extends Node3D\nfunc _ready():\n\tFx.spawn(self)\n")
    (tmp_path / "project.godot").write_text("[application]\nconfig/name=\"x\"\n")
    assert gs.lint_autoloads(tmp_path)
    added = gs.infer_class_names(tmp_path)
    assert added == ["Fx -> scripts/core/fx.gd"]
    assert (d / "fx.gd").read_text().startswith("class_name Fx\n")
    assert not gs.lint_autoloads(tmp_path)
    assert gs.infer_class_names(tmp_path) == []


def test_a_body_script_nobody_creates_is_reported(tmp_path):
    from core import godot_scenes as gs
    d = tmp_path / "scripts" / "core"
    d.mkdir(parents=True)
    (d / "player.gd").write_text("extends CharacterBody3D\nclass_name ArenaPlayer\n")
    (d / "enemy.gd").write_text("extends CharacterBody3D\nclass_name Drone\n")
    (d / "game.gd").write_text("extends Node3D\nfunc _ready():\n\tadd_child(Drone.new())\n")
    assert gs.uninstantiated_bodies(tmp_path) == ["res://scripts/core/player.gd (extends CharacterBody3D, class_name ArenaPlayer)"]


def test_a_missing_game_scene_gets_the_script_the_unit_wrote(tmp_path):
    from core import godot_scenes as gs
    d = tmp_path / "scripts" / "integration_pass"
    d.mkdir(parents=True)
    (d / "game.gd").write_text("extends Node3D\nfunc _ready():\n\tpass\n")
    made = gs.ensure_required_scenes(tmp_path, {"game": "integration_pass"}, dimension="3d")
    assert made == {"game": "integration_pass"}
    scene = (tmp_path / "scenes" / "game.tscn").read_text()
    assert 'path="res://scripts/integration_pass/game.gd"' in scene and 'type="Node3D"' in scene and "script = ExtResource" in scene
    assert not [p for p in gs.lint_scene(scene, tmp_path) if "script" in p.lower()]


def test_a_missing_game_scene_without_a_script_stays_an_empty_world(tmp_path):
    from core import godot_scenes as gs
    gs.ensure_required_scenes(tmp_path, {"game": "integration_pass"}, dimension="3d")
    scene = (tmp_path / "scenes" / "game.tscn").read_text()
    assert 'type="Node3D"' in scene and "script" not in scene


def test_preload_type_follows_the_file_extension():
    from core import godot_scenes as gs
    src = ('var bolt_scene: PackedScene = preload("res://scripts/core/bolt.gd")\n'
           'const MECH: GDScript = preload("res://scenes/mech.tscn")\n'
           'var ok: PackedScene = preload("res://scenes/game.tscn")\n'
           'var tex: Texture2D = preload("res://a.png")\n')
    out = gs.fix_preload_types(src)
    assert 'var bolt_scene: GDScript = preload("res://scripts/core/bolt.gd")' in out
    assert 'const MECH: PackedScene = preload("res://scenes/mech.tscn")' in out
    assert 'var ok: PackedScene = preload("res://scenes/game.tscn")' in out
    assert 'var tex: Texture2D = preload("res://a.png")' in out


def test_a_promoted_singleton_loses_its_class_name_again_after_the_unit_is_re_copied(tmp_path):
    from core import godot_scenes as gs
    d = tmp_path / "scripts" / "core"
    d.mkdir(parents=True)
    (d / "mech.gd").write_text("class_name Mech\nextends Node\nfunc go():\n\tpass\n")
    (d / "drone.gd").write_text("extends Node3D\nfunc _ready():\n\tMech.go()\n")
    (tmp_path / "project.godot").write_text("[application]\nconfig/name=\"x\"\n")
    assert gs.promote_singleton_classes(tmp_path) == {"Mech": "res://scripts/core/mech.gd"}
    (d / "mech.gd").write_text("class_name Mech\nextends Node\nfunc go():\n\tpass\n")   # the next assembly copies the unit's script again
    assert gs.promote_singleton_classes(tmp_path) == {}
    assert "class_name" not in (d / "mech.gd").read_text()

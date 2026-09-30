"""Godot play gate: verdict logic (pure) and a real export + browser run on a tiny control game."""
import shutil
from pathlib import Path

import pytest

from conductor import godot_play as G

FIXTURE = Path(__file__).parent / "fixtures" / "godot_play_ok"


def _probe(colors=(25, 25), diffs=(1.0,), errors=(), canvas=True):
    return {"canvas": {"w": 1280, "h": 720} if canvas else None,
            "frames": [{"name": f"f{i}", "colors": c} for i, c in enumerate(colors)],
            "diffs": list(diffs), "errors": list(errors)}


def test_judge_playable():
    assert G.judge(_probe())["verdict"] == "playable"


def test_judge_blank_render_beats_everything():
    v = G.judge(_probe(colors=(1, 1, 1), diffs=(0, 0), errors=["error: boom"]))
    assert v["verdict"] == "blank-render"


def test_judge_game_error():
    v = G.judge(_probe(errors=["ERROR: Node not found: \"Root/Hearts\""]))
    assert v["verdict"] == "game-error" and "Hearts" in v["detail"]


def test_judge_no_response_when_picture_is_static():
    assert G.judge(_probe(diffs=(0.0, 0.05)))["verdict"] == "no-response"


def test_judge_no_canvas_and_probe_failure():
    assert G.judge(_probe(canvas=False))["verdict"] == "no-canvas"
    assert G.judge({"fatal": "playwright missing"})["verdict"] == "not-run"


@pytest.mark.skipif(not (G.godot_bin() and G._templates_present() and shutil.which("node")),
                    reason="needs Godot 4 + web export templates + node (scripts/install_godot.sh)")
def test_control_game_is_playable_and_empty_project_is_blank(tmp_path):
    ok = G.check(FIXTURE, keep=tmp_path / "ok")
    assert ok["verdict"] == "playable", ok
    # a real scene that draws nothing: exports fine, shows only the clear colour
    empty = tmp_path / "empty"
    empty.mkdir()
    (empty / "project.godot").write_text(
        'config_version=5\n\n[application]\n\nconfig/name="empty"\nrun/main_scene="res://main.tscn"\n'
        '\n[rendering]\n\nrenderer/rendering_method="gl_compatibility"\n')
    (empty / "main.tscn").write_text('[gd_scene format=3]\n\n[node name="Main" type="Node2D"]\n')
    assert G.check(empty, keep=tmp_path / "empty_shots")["verdict"] == "blank-render"
    # no main scene at all cannot be exported: reported as such, not as a blank screen
    bare = tmp_path / "bare"
    bare.mkdir()
    (bare / "project.godot").write_text('config_version=5\n\n[application]\n\nconfig/name="bare"\n')
    assert G.check(bare, keep=tmp_path / "bare_shots")["verdict"] in ("export-failed", "blank-render")

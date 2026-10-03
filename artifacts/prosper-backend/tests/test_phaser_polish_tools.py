"""Phase 5d tools: the rotate hint, Phaser look baselines, the platformer knobs."""
import json
from pathlib import Path

from conductor.packs import baselines
from core.game_system_merger import ROTATE_FILE, TOUCH_FILE, add_rotate_hint

SEEDS = Path(__file__).resolve().parents[1] / "conductor" / "skill_seeds"
PAGE = "<html><head><title>x</title></head><body><script src='./phaser.min.js'></script></body></html>"


def test_rotate_hint_and_touch_script_are_added_once_to_a_phaser_page():
    t = add_rotate_hint({"index.html": PAGE})
    assert ROTATE_FILE in t and TOUCH_FILE in t and t["index.html"].count(ROTATE_FILE) == 1 and t["index.html"].count(TOUCH_FILE) == 1 and "</head>" in t["index.html"]
    again = add_rotate_hint(dict(t))
    assert again["index.html"].count(ROTATE_FILE) == 1 and again["index.html"].count(TOUCH_FILE) == 1


def test_rotate_hint_leaves_three_js_and_non_games_alone():
    assert TOUCH_FILE not in add_rotate_hint({"index.html": "<html><head></head><body><script src='./prosper/three-probe.js'>phaser</script></body></html>"})
    assert ROTATE_FILE not in add_rotate_hint({"index.html": "<html><head></head><body>hello</body></html>"})
    assert add_rotate_hint({}) == {}


def test_every_phaser_seed_carries_the_hint():
    seeds = [d for d in SEEDS.glob("phaser__*") if (d / "units" / "index.html").is_file()]
    assert len(seeds) >= 20
    for d in seeds:
        assert ROTATE_FILE in (d / "units" / "index.html").read_text(), d.name
        assert TOUCH_FILE in (d / "units" / "index.html").read_text(), d.name
        assert (d / "units" / ROTATE_FILE).is_file() and (d / "units" / TOUCH_FILE).is_file(), d.name


def test_phaser_baselines_use_the_tighter_threshold():
    assert baselines.threshold_for("phaser.runner.small") < baselines.threshold_for("threejs.arena_3d.small")


def test_phaser_look_compare_flags_a_black_screen(tmp_path, monkeypatch):
    monkeypatch.setattr(baselines, "DIR", tmp_path)
    good = [{"name": "g1_after_input", "sig": [120] * 144}]
    assert baselines.record("phaser.x.small", good)
    assert baselines.compare("phaser.x.small", [{"name": "g1_after_input", "sig": [121] * 144}])["status"] == "ok"
    assert baselines.compare("phaser.x.small", [{"name": "g1_after_input", "sig": [0] * 144}])["status"] == "changed"
    assert baselines.compare("phaser.x.small", [{"name": "g1_after_input", "sig": [135] * 144}])["status"] == "changed"     # 15 apart: past the Phaser bar, under the 3D one


def test_platformer_knobs_match_their_config_and_stay_in_the_safe_range():
    for g in ("small", "medium"):
        d = SEEDS / f"phaser__platformer__{g}"
        cfg = json.loads((d / "units/asset_manifest/config.json").read_text())
        knobs = json.loads((d / "pack.json").read_text())["knobs"]
        assert knobs and {k["key"] for k in knobs} == set(cfg), g
        for k in knobs:
            if k["type"] == "int":
                assert k["min"] <= k["default"] <= k["max"] and cfg[k["key"]] == k["default"]
    # a faster runner breaks the levels' reach check (seen at 320 and up), so run speed is not a knob
    assert "runSpeed" not in json.loads((SEEDS / "phaser__platformer__small/units/asset_manifest/config.json").read_text())


def test_no_template_page_references_a_script_that_is_missing():
    """A page that names ./prosper-touch.js while the file was not copied loads with a 404 (seed units and installed copies alike)."""
    import re
    roots = [p for p in (SEEDS.glob("phaser__*/units")) if (p / "index.html").is_file()]
    roots += [p for p in (SEEDS.parent.parent / "data" / "skills" / "templates").glob("phaser__*") if (p / "index.html").is_file()]
    assert roots
    for r in roots:
        for src in re.findall(r'<script[^>]*\bsrc="\./([^"]+)"', (r / "index.html").read_text()):
            assert (r / src).is_file(), f"{r}: index.html names ./{src} which is not there"

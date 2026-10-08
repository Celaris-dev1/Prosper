import json
from types import SimpleNamespace

from conductor import template_build as tb


def _spec(**kw):
    base = dict(id="tpl-test", title="Canyon Dash", one_liner="", description="a kart race through a desert canyon",
                genre="racing", platform="threejs")
    base.update(kw)
    return SimpleNamespace(**base)


def test_match_seed_racing_3d():
    seed = tb.match_seed("threejs", "racing", "kart race in a canyon")
    assert seed is not None and seed.name.startswith("threejs__racing_3d__")


def test_match_seed_phaser_and_miss():
    assert tb.match_seed("phaser+js", "platformer", "jump on platforms").name.startswith("phaser__platformer__")
    assert tb.match_seed("godot", "racing", "") is None


def test_validate_drops_bad_values():
    ks = tb.knobs(tb.match_seed("threejs", "racing", ""))
    got = tb.validate(ks, {"track": "spiral", "laps": 99, "timeOfDay": "night", "accent": "orange", "aiCount": 4.0})
    assert got == {"timeOfDay": "night", "aiCount": 4}


def test_build_writes_config_and_events(tmp_path):
    events = []
    store = SimpleNamespace(append_event=lambda e: events.append(e.kind))
    ask = lambda s, p: {"track": "twisty", "timeOfDay": "day", "accent": "#ff8800", "bogus": 1}
    v = tb.build(_spec(), tmp_path, store, ask=ask, gate_fn=lambda *a: {"verdict": "playable", "frames": [1]})
    assert v == {"verdict": "playable"}
    cfg = json.loads((tmp_path / "projects/tpl-test/units/asset_manifest/config.json").read_text())
    assert cfg["track"] == "twisty" and cfg["accent"] == "#ff8800" and cfg["title"] == "CANYON DASH"
    assert "bogus" not in cfg
    assert events == ["build.started", "template.applied", "browser.play", "build.completed"]


def test_build_falls_back_on_failed_gate(tmp_path):
    v = tb.build(_spec(), tmp_path, None, ask=lambda s, p: {}, gate_fn=lambda *a: {"verdict": "crashed"})
    assert v is None


def test_disabled_by_default(monkeypatch):
    monkeypatch.delenv("PROSPER_TEMPLATE_FIRST", raising=False)
    assert not tb.enabled()

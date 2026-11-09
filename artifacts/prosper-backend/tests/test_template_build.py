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


def test_on_for_threejs_by_default(monkeypatch):
    monkeypatch.delenv("PROSPER_TEMPLATE_FIRST", raising=False)
    assert tb.enabled() and tb.enabled_for("threejs") and not tb.enabled_for("phaser")
    monkeypatch.setenv("PROSPER_TEMPLATE_FIRST", "1")
    assert tb.enabled_for("phaser") and tb.enabled_for("threejs")
    monkeypatch.setenv("PROSPER_TEMPLATE_FIRST", "0")
    assert not tb.enabled() and not tb.enabled_for("threejs")


def test_engine_for_request(monkeypatch):
    monkeypatch.delenv("PROSPER_3D_ENGINE", raising=False)
    assert tb.engine_for("", "curling", "Stone Cold  a curling match against a bot team") == "threejs"     # 3D-only game, no engine named
    assert tb.engine_for("", "shooter", "Dust Bowl  a 3D arena shooter") == "threejs"
    assert tb.engine_for("phaser+js", "racing", "a low-poly kart racer") == "threejs"                       # a 3D brief sent with the Phaser default
    assert tb.engine_for("", "racing", "Neon Racer  a car game") == "phaser"                                # a 2D seed of that name exists
    assert tb.engine_for("", "curling", "a pixel art top-down curling game") == "phaser"                    # the brief says 2D
    assert tb.engine_for("threejs", "puzzle", "a pixel art puzzle") == "phaser"
    assert tb.engine_for("godot", "shooter", "a 3D arena shooter") is None                                  # Godot was named: no web template
    monkeypatch.setenv("PROSPER_3D_ENGINE", "godot")
    assert tb.engine_for("", "shooter", "Dust Bowl  a 3D arena shooter") is None
    assert tb.engine_for("", "curling", "Stone Cold  a curling match") == "phaser"


def _play(*a):
    return {"verdict": "playable"}


def test_unnamed_3d_request_builds_from_the_threejs_template(tmp_path, monkeypatch):
    monkeypatch.delenv("PROSPER_TEMPLATE_FIRST", raising=False)
    monkeypatch.delenv("PROSPER_3D_ENGINE", raising=False)
    events = []
    store = SimpleNamespace(append_event=lambda e: events.append((e.kind, e.payload)))
    spec = _spec(id="tpl-curl", title="Stone Cold", description="a curling match on ice against a bot team", genre="curling", platform="")
    assert tb.build(spec, tmp_path, store, ask=lambda s, p: {}, gate_fn=_play) == {"verdict": "playable"}
    assert events[0][1]["template"].startswith("threejs__curling_3d__")
    assert (tmp_path / "projects/tpl-curl/units/index.html").is_file()


def test_2d_request_is_not_templated_by_default(tmp_path, monkeypatch):
    monkeypatch.delenv("PROSPER_TEMPLATE_FIRST", raising=False)
    spec = _spec(id="tpl-2d", title="Hop Hop Platformer", description="a platformer: jump on platforms", genre="platformer", platform="phaser+js")
    assert tb.build(spec, tmp_path, None, ask=lambda s, p: {}, gate_fn=_play) is None
    monkeypatch.setenv("PROSPER_TEMPLATE_FIRST", "1")
    assert tb.build(spec, tmp_path, None, ask=lambda s, p: {}, gate_fn=_play) == {"verdict": "playable"}


def test_2d_seed_must_be_named_in_brief():
    # turn_based covers card games; a checkers brief must not become one
    assert tb.match_seed("phaser", "board", "Fantasy Checkers  checkers on a castle board") is None
    assert tb.match_seed("phaser", "platformer", "Penguin Endless Runner  slide on ice").name.startswith("phaser__runner__")


def test_3d_genre_label_names_the_template():
    assert tb.match_seed("threejs", "space_trader", "Nebula Courier  haul cargo between stations").name.startswith("threejs__space_trader__")
    assert tb.match_seed("threejs", "strategy", "Highland Siege  build a city and siege castles").name.startswith("threejs__strategy_3d__")


def test_3d_theme_from_brief_reaches_the_page(tmp_path):
    ask = lambda s, p: {"theme": "snow"} if '"snow"' in p or "snow" in p else {}
    v = tb.build(_spec(id="snowy", title="Snowbound", description="survive a frozen winter", genre="survival"), tmp_path,
                 None, ask=ask, gate_fn=lambda *a: {"verdict": "playable"})
    cfg = json.loads((tmp_path / "projects/snowy/units/asset_manifest/config.json").read_text())
    assert v and cfg["theme"] == "snow"


def test_runner_hero_from_brief(tmp_path):
    seed = tb.match_seed("phaser", "runner", "Penguin Endless Runner  slide on ice")
    assert any(k["key"] == "hero" for k in tb.knobs(seed))
    got = tb.fill_knobs(seed, "Penguin Dash", "slide on ice", ask=lambda s, p: {"hero": "penguin", "theme": "snow"})
    assert got["hero"] == "penguin" and got["theme"] == "snow"
    assert tb.validate(tb.knobs(seed), {"hero": "dragon"}) == {}

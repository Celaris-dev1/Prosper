from conductor import platform_routing as R
from conductor.game_families import family_of_3d


def test_2d_request_naming_godot_goes_to_phaser():
    plat, why = R.route_platform("godot", "platformer", "a cute jumping game")
    assert plat == "phaser" and why


def test_unspecified_engine_defaults_by_dimension():
    assert R.route_platform("", "puzzle", "match 3 gems")[0] == "phaser"
    assert R.route_platform("", "shooter", "3D arena shooter")[0] == "threejs"


def test_3d_request_with_phaser_goes_to_the_3d_engine():
    assert R.route_platform("phaser", "racing", "low-poly kart racer")[0] == "threejs"


def test_explicit_2d_cue_beats_3d_cue():
    assert R.dimension_of("rpg", "top-down 2D dungeon with 3D-style lighting") == "2d"


def test_other_engines_untouched_and_no_reason():
    assert R.route_platform("roblox", "obby", "3d obby") == ("roblox", None)
    assert R.route_platform("godot", "shooter", "3d shooter") == ("godot", None)
    assert R.route_platform("phaser+js", "puzzle", "match 3") == ("phaser", None)


def test_build_shape_by_size_and_signals():
    assert R.build_shape("godot", "small 3d jumper", 2) == "client_only"
    assert R.build_shape("godot", "small 3d jumper", 4) == "client_server"
    assert R.build_shape("godot", "3d arena shooter with friends online", 2) == "client_server"
    assert R.build_shape("phaser", "online leaderboard", 9) == "client_only"


def test_solo_detection():
    assert R.is_solo("a solo offline game") and not R.is_solo("a co-op game")


def test_3d_families():
    assert family_of_3d("shooter", "3D arena shooter") == "arena_3d"
    assert family_of_3d("racing", "kart racer") == "racing_3d"
    assert family_of_3d("survival", "co-op survival crafting") == "survival_coop_3d"
    assert family_of_3d("puzzle", "match 3 gems") == "unknown_3d"
    assert family_of_3d("racing_3d", "") == "racing_3d"


def test_threejs_is_a_3d_engine(monkeypatch):
    assert R.route_platform("threejs", "shooter", "3d arena shooter") == ("threejs", None)
    assert R.route_platform("three.js", "shooter", "3d arena shooter") == ("threejs", None)
    plat, why = R.route_platform("threejs", "puzzle", "match 3 gems")
    assert plat == "phaser" and "three.js" in why
    assert R.build_shape("threejs", "online 3d arena", 2) == "client_server"


def test_default_3d_engine_knob(monkeypatch):
    monkeypatch.delenv("PROSPER_3D_ENGINE", raising=False)
    assert R.default_3d_engine() == "threejs"
    assert R.route_platform("godot", "shooter", "3d arena shooter") == ("godot", None)      # a named engine is kept
    monkeypatch.setenv("PROSPER_3D_ENGINE", "godot")
    assert R.route_platform("", "shooter", "3d arena shooter")[0] == "godot"
    assert R.route_platform("phaser", "racing", "low-poly kart racer")[0] == "godot"
    assert R.route_platform("threejs", "shooter", "3d arena shooter") == ("threejs", None)
    monkeypatch.setenv("PROSPER_3D_ENGINE", "nonsense")
    assert R.route_platform("", "shooter", "3d arena shooter")[0] == "threejs"


def test_2d_cue():
    assert R.has_2d_cue("platformer", "a pixel art side-scroller")
    assert not R.has_2d_cue("curling", "a curling match on ice")

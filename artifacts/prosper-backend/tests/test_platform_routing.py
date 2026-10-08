from conductor import platform_routing as R
from conductor.game_families import family_of_3d


def test_2d_request_naming_godot_goes_to_phaser():
    plat, why = R.route_platform("godot", "platformer", "a cute jumping game")
    assert plat == "phaser" and why


def test_unspecified_engine_defaults_by_dimension():
    assert R.route_platform("", "puzzle", "match 3 gems")[0] == "phaser"
    assert R.route_platform("", "shooter", "3D arena shooter")[0] == "godot"


def test_3d_request_with_phaser_goes_to_godot():
    assert R.route_platform("phaser", "racing", "low-poly kart racer")[0] == "godot"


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
    monkeypatch.setenv("PROSPER_3D_ENGINE", "threejs")
    assert R.route_platform("", "shooter", "3d arena shooter")[0] == "threejs"
    assert R.route_platform("phaser", "racing", "low-poly kart racer")[0] == "threejs"
    assert R.route_platform("godot", "shooter", "3d arena shooter") == ("godot", None)
    monkeypatch.setenv("PROSPER_3D_ENGINE", "nonsense")
    assert R.route_platform("", "shooter", "3d arena shooter")[0] == "godot"


def test_three_builds_route_three_through_the_probe_wrapper():
    import re
    from core.game_system_merger import _ensure_phaser_entrypoint
    main = "import * as THREE from 'three';\nconst r = new THREE.WebGLRenderer();\n"
    html = '<!doctype html><html><body><script type="module" src="./main.js"></script></body></html>'   # no <head>
    out = _ensure_phaser_entrypoint({"main.js": main, "index.html": html}, "t", "threejs")
    maps = dict(re.findall(r'"(three[^"]*)": "([^"]+)"', out["index.html"]))
    assert maps["three"] == "./prosper/three-probe.js" and maps["three-real"] == "./prosper/three/three.module.min.js"
    assert "prosper/three-probe.js" in out and "prosper/prosper-probe.js" in out and "prosper/three/three.module.min.js" in out
    # addons always ship: prosper/assets loads models through GLTFLoader
    assert "prosper/three/addons/loaders/GLTFLoader.js" in out
    assert "prosper/look-kit.js" in out and "prosper/prosper-assets.js" in out
    assert "phaser.min.js" not in out                     # a three.js build needs no Phaser
    # a unit's own import map keeps its three URL, as three-real
    own = ('<!doctype html><html><head><script type="importmap">{"imports":{"three":"https://unpkg.com/three@0.160.0/'
           'build/three.module.js"}}</script></head><body><script type="module" src="./main.js"></script></body></html>')
    out2 = _ensure_phaser_entrypoint({"main.js": main, "index.html": own}, "t", "threejs")
    maps2 = dict(re.findall(r'"(three[^"]*)": "([^"]+)"', out2["index.html"]))
    assert maps2["three"] == "./prosper/three-probe.js" and "unpkg.com" in maps2["three-real"]
    # addons resolve to the vendored copies with their directory layout
    main2 = main + "import { EffectComposer } from 'three/addons/postprocessing/EffectComposer.js';\n"
    out3 = _ensure_phaser_entrypoint({"main.js": main2, "index.html": html}, "t", "threejs")
    maps3 = dict(re.findall(r'"(three[^"]*)": "([^"]+)"', out3["index.html"]))
    assert maps3["three/addons/postprocessing/EffectComposer.js"] == "./prosper/three/addons/postprocessing/EffectComposer.js"
    assert "prosper/three/addons/postprocessing/EffectComposer.js" in out3 and "prosper/three/addons/shaders/CopyShader.js" in out3


def test_web_probe_templates_match_the_seed_copy():
    from pathlib import Path
    root = Path(__file__).resolve().parent.parent
    assert (root / "core/web_templates/prosper-probe.js").read_text() == \
        (root / "conductor/skill_seeds/threejs__arena_3d__small/units/prosper/prosper-probe.js").read_text()


def test_probe_wrapper_keeps_named_and_default_exports():
    from pathlib import Path
    w = (Path(__file__).resolve().parent.parent / "core/web_templates/three-probe.js").read_text()
    assert "export * from 'three-real'" in w and "class WebGLRenderer" in w and "export default" in w and "installProbe(this)" in w

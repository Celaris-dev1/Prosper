import json
from pathlib import Path

from conductor import look3d

PAGE = """<!DOCTYPE html><html><head>
  <script type="importmap">
{"imports": {"three": "./prosper/three-probe.js", "three-real": "./prosper/three/three.module.min.js"}}
</script>
  <script type="module" src="./main.js"></script>
</head><body></body></html>"""


def _imports(units: Path):
    html = (units / "index.html").read_text()
    return json.loads(look3d._MAP_RE.search(html).group(2))["imports"]


def test_inject_wraps_probe_and_is_idempotent(tmp_path):
    (tmp_path / "index.html").write_text(PAGE)
    assert look3d.inject(tmp_path, "A snowy mountain rally")
    assert look3d.inject(tmp_path, "A snowy mountain rally")
    imp = _imports(tmp_path)
    assert imp["three"] == "./prosper/three-look.js"
    assert imp["three-real"] == "./prosper/three/three.module.min.js"
    wrapper = (tmp_path / "prosper" / "three-look.js").read_text()
    assert "from './three-probe.js'" in wrapper and "__BASE__" not in wrapper
    assert json.loads((tmp_path / "prosper" / "look.json").read_text())["look"] == "snow"
    assert "three-real" in (tmp_path / "prosper" / "look-boost.js").read_text()


def test_inject_moves_cdn_three_to_three_real(tmp_path):
    (tmp_path / "index.html").write_text(PAGE.replace(
        '"three": "./prosper/three-probe.js", "three-real": "./prosper/three/three.module.min.js"',
        '"three": "https://cdn.jsdelivr.net/npm/three@0.160.0/build/three.module.js"'))
    assert look3d.inject(tmp_path, "")
    imp = _imports(tmp_path)
    assert imp["three-real"].startswith("https://cdn.jsdelivr.net")
    assert "from 'three-real'" in (tmp_path / "prosper" / "three-look.js").read_text()


def test_template_builds_and_switch_are_left_alone(tmp_path, monkeypatch):
    (tmp_path / "index.html").write_text(PAGE)
    (tmp_path / "runtime").mkdir()
    (tmp_path / "runtime" / "Look.js").write_text("")
    assert not look3d.inject(tmp_path, "")
    (tmp_path / "runtime" / "Look.js").unlink()
    monkeypatch.setenv("PROSPER_LOOK_BOOST", "0")
    assert not look3d.inject(tmp_path, "")


def test_pick():
    assert look3d.pick("Neon cyber racer") == "neon"
    assert look3d.pick("Asteroid miner in deep space") == "space"
    assert look3d.pick("Farm tycoon") == "day"


def test_art_card_is_the_look_part_of_the_threejs_contract(monkeypatch):
    from conductor import builder, look3d
    monkeypatch.delenv("PROSPER_ART_CARD", raising=False)
    card = look3d.art_card()
    assert "FORMS" in card and "InstancedMesh" in card and card.endswith("\n")
    assert "emissive materials with bloom" not in card            # the old advice: effects before shape
    assert builder._look3d_art_card() == card
    monkeypatch.setenv("PROSPER_ART_CARD", "0")
    assert look3d.art_card().startswith("- Make it look good")    # the old line, for a before/after baseline

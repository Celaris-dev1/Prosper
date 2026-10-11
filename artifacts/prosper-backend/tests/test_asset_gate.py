import json

from conductor.asset_fetcher import asset_gate, polyhaven_fetcher
from conductor.asset_fetcher.asset_credits import AssetCredits
from conductor.asset_fetcher.asset_result import AssetResult


def _gltf(tmp_path, pos_min, pos_max, count=3, name="m.gltf", uri=None):
    doc = {"asset": {"version": "2.0"},
           "meshes": [{"primitives": [{"attributes": {"POSITION": 0}}]}],
           "accessors": [{"count": count, "min": pos_min, "max": pos_max}]}
    if uri:
        doc["buffers"] = [{"uri": uri, "byteLength": 1}]
    p = tmp_path / name
    p.write_text(json.dumps(doc))
    return p


def test_gate_accepts_a_sane_model(tmp_path):
    info = asset_gate.inspect_model(_gltf(tmp_path, [0, 0, 0], [1, 2, 1]))
    assert info["problems"] == [] and info["size"] == [1, 2, 1] and info["triangles"] == 1


def test_gate_flags_scale_missing_buffer_and_missing_file(tmp_path):
    huge = asset_gate.inspect_model(_gltf(tmp_path, [0, 0, 0], [4000, 1, 1]))
    assert any("needs a scale" in p for p in huge["problems"])
    nobuf = asset_gate.inspect_model(_gltf(tmp_path, [0, 0, 0], [1, 1, 1], name="b.gltf", uri="b.bin"))
    assert any("b.bin" in p for p in nobuf["problems"])
    assert asset_gate.inspect_model(tmp_path / "nope.glb")["problems"] == ["file missing"]


def test_polyhaven_search_ranks_name_matches(monkeypatch):
    monkeypatch.setitem(polyhaven_fetcher._CATALOGUE, "at", 1e18)
    monkeypatch.setitem(polyhaven_fetcher._CATALOGUE, "data", {
        "barrel_01": {"name": "Barrel 01", "tags": ["wood"], "categories": ["containers"]},
        "chair_01": {"name": "Chair", "tags": ["barrel"], "categories": ["furniture"]},
        "rock_01": {"name": "Rock", "tags": [], "categories": ["nature"]}})
    # a tag alone is not enough any more: the chair tagged "barrel" is not a barrel (a cassette *player* was the "player ship")
    assert polyhaven_fetcher.search(["barrel"]) == ["barrel_01"]


def test_credits_name_the_real_source(tmp_path):
    c = AssetCredits(str(tmp_path / "c.md"))
    c.add_result(AssetResult("crate", tmp_path, "CC0", "", "https://polyhaven.com/a/crate", "Poly Haven: crate", 4))
    text = c.generate_credits_file().read_text()
    assert "polyhaven.com/a/crate" in text and "Kenney" not in text


def test_material_keywords_are_short_surface_words():
    from conductor.asset_fetcher.asset_router import _audio_search_keywords
    kws = _audio_search_keywords("material", "arena_floor", "dark metal floor plates")
    assert kws[0] == "floor metal" and "dark" not in " ".join(kws) and "arena" not in " ".join(kws)


def test_3d_hints_become_models_and_materials_2d_get_no_models():
    from conductor.asset_fetcher.asset_router import build_asset_manifest_from_spec as b
    hints = [{"name": "crate", "prompt": "wooden crate"}, {"name": "arena_floor", "prompt": "metal floor"}]
    t = {e["entity_id"]: e["type"] for e in b("Rift", "arena_3d", "threejs", hints, 6)}
    assert t["hint_crate"] == "model" and t["hint_arena_floor"] == "material"
    flat = b("Hop", "platformer", "phaser", hints, 8)
    assert all(e["type"] != "model" for e in flat)


def _img(path, boxes, size=(120, 120)):
    from PIL import Image, ImageDraw
    im = Image.new("RGBA", size, (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    for b in boxes:
        d.ellipse(b, fill=(255, 255, 255, 255))
    im.save(path)
    return path


def test_sprite_gate_rejects_a_sheet_and_wrong_shapes(tmp_path):
    from conductor.asset_fetcher.asset_gate import inspect_sprite
    sheet = _img(tmp_path / "sheet.png", [(0, 0, 30, 30), (45, 0, 75, 30), (90, 0, 119, 30), (0, 60, 30, 90)])
    assert any("sprite sheet" in p for p in inspect_sprite(sheet, "ball")["problems"])
    one = _img(tmp_path / "one.png", [(10, 10, 110, 110)])
    assert inspect_sprite(one, "ball")["problems"] == []
    assert any("wide bar" in p for p in inspect_sprite(one, "paddle")["problems"])
    bar = _img(tmp_path / "bar.png", [(0, 40, 119, 70)])
    assert inspect_sprite(bar, "paddle")["problems"] == []
    assert any("round" in p for p in inspect_sprite(bar, "ball")["problems"])

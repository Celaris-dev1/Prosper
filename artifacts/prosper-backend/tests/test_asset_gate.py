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
    assert polyhaven_fetcher.search(["barrel"]) == ["barrel_01", "chair_01"]


def test_credits_name_the_real_source(tmp_path):
    c = AssetCredits(str(tmp_path / "c.md"))
    c.add_result(AssetResult("crate", tmp_path, "CC0", "", "https://polyhaven.com/a/crate", "Poly Haven: crate", 4))
    text = c.generate_credits_file().read_text()
    assert "polyhaven.com/a/crate" in text and "Kenney" not in text

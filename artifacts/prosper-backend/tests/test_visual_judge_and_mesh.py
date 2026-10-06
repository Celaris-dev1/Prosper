import json
import struct
from pathlib import Path

from conductor import visual_judge
from conductor.asset_fetcher import asset_gate


def _glb(path: Path, tris: int, size):
    n = tris * 3
    gl = {"asset": {"version": "2.0"}, "meshes": [{"primitives": [{"attributes": {"POSITION": 0}, "indices": 1}]}],
          "accessors": [{"count": n, "min": [0, 0, 0], "max": list(size)}, {"count": n}]}
    j = json.dumps(gl).encode(); j += b" " * (-len(j) % 4)
    path.write_bytes(b"glTF" + struct.pack("<II", 2, 12 + 8 + len(j)) + struct.pack("<I", len(j)) + b"JSON" + j)
    return path


def test_mesh_ok(tmp_path):
    assert asset_gate.check_generated_mesh(_glb(tmp_path / "a.glb", 2000, [1, 1.2, 1]))["ok"]


def test_mesh_too_coarse_and_slab(tmp_path):
    r = asset_gate.check_generated_mesh(_glb(tmp_path / "b.glb", 40, [1, 1, 1]))
    assert not r["ok"] and any("too coarse" in p for p in r["problems"])
    r = asset_gate.check_generated_mesh(_glb(tmp_path / "c.glb", 2000, [4, 0.05, 4]))
    assert not r["ok"] and any("degenerate" in p for p in r["problems"])


def test_judge_none_without_shots(tmp_path):
    assert visual_judge.judge(tmp_path) is None


def test_judge_parses_scores(tmp_path, monkeypatch):
    (tmp_path / "play1.png").write_bytes(b"x")
    monkeypatch.setattr(visual_judge.vision, "ask", lambda *a, **k: '{"lighting":8,"composition":6,"scenery":4,"colour":7,"readability":9,"brief_match":5,"fixes":["add trees","more fog"]}')
    r = visual_judge.judge(tmp_path, "a racer")
    assert r["score"] == 65 and r["fixes"] == ["add trees", "more fog"]


def test_judge_unmeasured_is_none(tmp_path, monkeypatch):
    (tmp_path / "play1.png").write_bytes(b"x")
    monkeypatch.setattr(visual_judge.vision, "ask", lambda *a, **k: None)
    assert visual_judge.judge(tmp_path) is None

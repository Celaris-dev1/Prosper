"""3D/audio kit fetcher: extraction rules, the CC0 requirement, catalog, pick -> licensing engine."""
import io
import json
import struct
import zipfile
from pathlib import Path

import pytest

from conductor.asset_fetcher import asset_gate, kits3d
from conductor.packs import licenses


def _glb(lo=(0, 0, 0), hi=(1, 2, 1), tris=2) -> bytes:
    j = json.dumps({"asset": {"version": "2.0"}, "meshes": [{"primitives": [{"attributes": {"POSITION": 0}, "indices": 1}]}],
                    "accessors": [{"min": list(lo), "max": list(hi), "count": 4}, {"count": tris * 3}]}).encode()
    j += b" " * (-len(j) % 4)
    body = struct.pack("<II", len(j), 0x4E4F534A) + j
    return struct.pack("<4sII", b"glTF", 2, 12 + len(body)) + body


def _zip(files: dict) -> bytes:
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w") as z:
        for n, d in files.items():
            z.writestr(n, d)
    return b.getvalue()


KIT = {
    "License.txt": "Space Kit\nLicense: (Creative Commons Zero, CC0)\n",
    "Models/GLTF format/craft_a.glb": _glb(),
    "Models/GLTF format/craft_b.glb": _glb(hi=(4, 1, 1)),
    "Models/OBJ format/craft_a.obj": "o x",
    "Models/GLTF format/Textures/colormap.png": b"png",
    "Preview.png": b"preview",
}


@pytest.fixture(autouse=True)
def cache(tmp_path, monkeypatch):
    monkeypatch.setenv("PROSPER_ASSET_KITS_DIR", str(tmp_path / "kits"))


def test_glb_binary_is_parsed_by_the_asset_gate(tmp_path):
    """Regression: the GLB header check compared the JSON data to b'JSON' and rejected every real GLB."""
    p = tmp_path / "m.glb"
    p.write_bytes(_glb(hi=(1, 2, 1), tris=5))
    i = asset_gate.inspect_model(p)
    assert i["problems"] == [] and i["triangles"] == 5 and i["size"] == [1, 2, 1]
    p.write_bytes(b"glTF" + b"\0" * 20)
    assert "not JSON" in asset_gate.inspect_model(p)["problems"][0]


def test_fetch_keeps_glb_and_the_shared_texture_only(monkeypatch):
    monkeypatch.setattr(kits3d, "_download", lambda slug: _zip(KIT))
    d = kits3d.fetch_kit("space-kit")
    names = {p.relative_to(d).as_posix() for p in d.rglob("*") if p.is_file()}
    assert {"models/craft_a.glb", "models/craft_b.glb", "models/Textures/colormap.png", "LICENSE.txt", "kit.json"} <= names
    assert not any(n.endswith((".obj", "Preview.png")) for n in names)
    assert json.loads((d / "kit.json").read_text())["license"] == "CC0-1.0"


def test_a_kit_without_a_cc0_license_is_refused(monkeypatch):
    monkeypatch.setattr(kits3d, "_download", lambda s: _zip({**KIT, "License.txt": "All rights reserved"}))
    with pytest.raises(RuntimeError, match="does not say CC0"):
        kits3d.fetch_kit("space-kit")
    monkeypatch.setattr(kits3d, "_download", lambda s: _zip({k: v for k, v in KIT.items() if k != "License.txt"}))
    with pytest.raises(RuntimeError, match="no License"):
        kits3d.fetch_kit("space-kit", force=True)


def test_unknown_kit_is_an_error():
    with pytest.raises(KeyError):
        kits3d.fetch_kit("evil-kit")


def test_catalog_reports_size_triangles_and_filters_by_tag(monkeypatch):
    monkeypatch.setattr(kits3d, "_download", lambda s: _zip(KIT))
    rows = kits3d.catalog("space-kit")
    assert {r["name"] for r in rows} == {"craft_a", "craft_b"}
    assert next(r for r in rows if r["name"] == "craft_b")["size"] == [4, 1, 1]
    assert [r["name"] for r in kits3d.catalog("space-kit", "b")] == ["craft_b"]


def test_pick_copies_files_and_the_licensing_engine_accepts_them(monkeypatch, tmp_path):
    monkeypatch.setattr(kits3d, "_download", lambda s: _zip(KIT))
    dest = tmp_path / "tpl"
    r = kits3d.pick("space-kit", ["craft_a", "nope"], dest)
    assert r["missing"] == ["nope"] and "assets3d/craft_a.glb" in r["copied"]
    assert (dest / "assets3d" / "Textures" / "colormap.png").is_file() and (dest / "assets3d" / "LICENSE-space-kit.txt").is_file()
    a = licenses.audit(dest)
    assert a["ok"], a["blocked"]
    assert a["licenses"] == ["CC0-1.0"] and a["uncovered"] == []
    (dest / "assets3d" / "extra.glb").write_bytes(b"x")                      # a file nobody recorded is caught
    a = licenses.audit(dest)
    assert not a["ok"] and a["uncovered"] == ["assets3d/extra.glb"]
    kits3d.pick("space-kit", ["craft_b"], dest)                              # a second pick extends the record
    assert licenses.audit(dest)["uncovered"] == ["assets3d/extra.glb"]


def _png(w, h) -> bytes:
    return b"\x89PNG\r\n\x1a\n" + struct.pack(">I", 13) + b"IHDR" + struct.pack(">II", w, h) + b"\x08\x06\x00\x00\x00"


UI_KIT = {
    "License.txt": "UI Pack\nLicense: (Creative Commons Zero, CC0)\n",
    "PNG/Blue/button_a.png": _png(190, 49),
    "PNG/Blue/icon_b.png": _png(32, 32),
    "Preview.png": _png(10, 10),
}


def test_a_2d_texture_kit_is_catalogued_with_sizes_and_can_be_picked(monkeypatch, tmp_path):
    monkeypatch.setattr(kits3d, "_download", lambda s: _zip(UI_KIT))
    rows = kits3d.catalog("ui-pack")
    assert {r["name"]: r["size"] for r in rows} == {"button_a": [190, 49], "icon_b": [32, 32]}      # the preview render is not an asset
    assert [r["name"] for r in kits3d.catalog("ui-pack", "icon")] == ["icon_b"]
    dest = tmp_path / "tpl"
    r = kits3d.pick("ui-pack", ["button_a"], dest, subdir="assets")
    assert r["missing"] == [] and (dest / "assets" / "button_a.png").is_file()
    assert licenses.audit(dest)["ok"]

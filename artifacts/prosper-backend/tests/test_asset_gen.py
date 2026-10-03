"""Generated assets: the licence policy decides which models may run, every output gets a provenance record that the licensing
engine covers, and the router's last tier is opt-in and can never break a build. Real model runs need PROSPER_RUN_MODELS=1."""
import json
import os
from pathlib import Path

import pytest

from conductor import asset_gen
from conductor.asset_gen import provenance, registry, router
from conductor.packs import licenses


def test_policy_allows_open_models_and_refuses_the_rest():
    assert registry.usable("triposr")["ok"] and registry.usable("sdxs-512")["ok"] and registry.usable("tiny-sd")["ok"]
    bad = registry.usable("sd-turbo")
    assert not bad["ok"] and "licence" in bad["reason"].lower() or "license" in bad["reason"].lower()
    assert not registry.usable("no-such-model")["ok"]
    # a non-commercial model is refused for a game that is sold, allowed for a hobby game
    registry.BACKENDS["_nc"] = {"kind": "image", "repo": "x/y", "license": "CC-BY-NC-4.0", "code_license": "", "needs": [], "seconds": 1, "module": "image_diffusers", "summary": ""}
    try:
        assert not registry.usable("_nc", "commercial")["ok"] and registry.usable("_nc", "noncommercial")["ok"]
    finally:
        del registry.BACKENDS["_nc"]


def test_openrail_is_allowed_with_a_use_restriction_warning_and_generated_output_is_clean():
    v = licenses.check(["OpenRAIL++", "CreativeML-OpenRAIL-M", "LicenseRef-Generated", "MIT"])
    assert v["ok"] and len(v["warnings"]) == 2 and "MIT" in v["attribution_required"]
    assert licenses.normalize("openrail++") == "OpenRAIL++" and licenses.normalize("generated") == "LicenseRef-Generated"


def test_choose_skips_what_is_not_installed(monkeypatch):
    monkeypatch.setattr(registry, "available", lambda b: {"ok": b == "tiny-sd", "missing": []})
    assert registry.choose("image") == "tiny-sd" and registry.choose("mesh") is None
    monkeypatch.setattr(registry, "available", lambda b: {"ok": True, "missing": []})
    assert registry.choose("image") == "sdxs-512" and registry.choose("mesh") == "triposr"      # the fastest approved one
    assert registry.choose("image", prefer="tiny-sd") == "tiny-sd"


def test_generation_is_refused_before_anything_runs(tmp_path):
    with pytest.raises(asset_gen.Refused):
        asset_gen.generate_image("a barrel", tmp_path, "b", backend="sd-turbo")
    with pytest.raises(asset_gen.Refused):
        asset_gen.generate_image("a barrel", tmp_path, "b", backend="triposr")        # a mesh backend is not an image backend
    assert not list(tmp_path.rglob("*"))


def test_provenance_record_is_covered_by_the_licensing_scan_and_audited(tmp_path):
    f = tmp_path / "assets3d" / "barrel.glb"
    f.parent.mkdir(parents=True)
    f.write_bytes(b"glTF-fake")
    rec = provenance.record(["barrel.glb"], "triposr", {"policy": "commercial", "warnings": []}, "a barrel", 3, {"faces": 100}, {"barrel.glb": f}, revision="abc")
    provenance.append(tmp_path, "assets3d", rec)
    provenance.append(tmp_path, "assets3d", rec)                                       # same paths: replaced, not duplicated
    data = json.loads((tmp_path / "assets3d" / "licenses.json").read_text())
    assert len(data["records"]) == 1
    ev = json.loads(data["records"][0]["evidence"])
    assert ev["model"] == "stabilityai/TripoSR" and ev["model_license"] == "MIT" and ev["seed"] == 3 and ev["revision"] == "abc" and len(ev["sha256"]["barrel.glb"]) == 64
    scan = licenses.scan(tmp_path)
    assert scan["uncovered"] == [] and "LicenseRef-Generated" in scan["licenses"], scan
    assert licenses.check(scan["licenses"])["ok"]
    assert provenance.audit(tmp_path)["ok"]
    # a record whose model licence no longer passes the policy fails the audit
    data["records"][0]["evidence"] = json.dumps({**ev, "model_license": "CC-BY-NC-4.0"})
    (tmp_path / "assets3d" / "licenses.json").write_text(json.dumps(data))
    a = provenance.audit(tmp_path)
    assert not a["ok"] and a["problems"][0]["model"] == "stabilityai/TripoSR"


def test_router_tier_is_off_by_default_and_never_raises(monkeypatch, tmp_path):
    monkeypatch.delenv("PROSPER_ASSET_GEN", raising=False)
    assert router.route("barrel", ["barrel"], "model") is None
    monkeypatch.setenv("PROSPER_ASSET_GEN", "1")
    monkeypatch.setenv("PROSPER_GENERATED_ASSETS_DIR", str(tmp_path))

    def boom(*a, **k):
        raise asset_gen.Refused("no model installed")
    monkeypatch.setattr(asset_gen, "generate_mesh", boom)
    monkeypatch.setattr(asset_gen, "generate_sprite", boom)
    assert router.route("barrel", ["barrel"], "model") is None and router.route("hero", ["hero"], "sprite") is None
    assert router.route("shot", ["laser"], "sfx") is None                              # audio is not generated here


def test_router_returns_a_tier_4_result_when_generation_works(monkeypatch, tmp_path):
    monkeypatch.setenv("PROSPER_ASSET_GEN", "1")
    monkeypatch.setenv("PROSPER_GENERATED_ASSETS_DIR", str(tmp_path))
    monkeypatch.setattr(asset_gen, "generate_mesh", lambda p, d, n, **k: {"path": str(Path(d) / "assets3d" / f"{n}.glb"), "mesh_backend": "triposr"})
    monkeypatch.setattr(asset_gen, "generate_sprite", lambda p, d, n, **k: {"path": str(Path(d) / "images" / f"{n}.png"), "backend": "sdxs-512"})
    m = router.route("Old Barrel!", ["wooden barrel"], "3d model")
    assert m.tier_used == 4 and m.file_path.name == "old_barrel.glb" and m.pack_name == "Generated: triposr" and licenses.normalize(m.license) == "LicenseRef-Generated"
    s = router.route("hero", ["knight portrait"], "portrait")
    assert s.file_path.name == "hero.png" and s.pack_name == "Generated: sdxs-512"


def test_asset_router_calls_the_generation_tier_last(monkeypatch, tmp_path):
    from conductor.asset_fetcher import asset_router as ar
    for fn in ("fetch_kenney_asset", "fetch_oga_asset", "fetch_itch_asset", "fetch_polyhaven_model"):
        monkeypatch.setattr(ar, fn, lambda *a, **k: None)
    monkeypatch.setattr(ar, "_current_manifest", None)
    monkeypatch.setattr(ar.AssetCache, "get", lambda self, *a, **k: None)
    monkeypatch.setenv("PROSPER_ASSET_GEN", "1")
    monkeypatch.setenv("PROSPER_GENERATED_ASSETS_DIR", str(tmp_path))
    monkeypatch.setattr(asset_gen, "generate_sprite", lambda p, d, n, **k: {"path": str(Path(d) / "images" / f"{n}.png"), "backend": "sdxs-512"})
    r = ar.route_asset("hero", ["knight"], "sprite")
    assert r and r["metadata"]["source"] == "tier_4" and licenses.normalize(r["metadata"]["license"]) == "LicenseRef-Generated"
    monkeypatch.delenv("PROSPER_ASSET_GEN")
    ar._current_manifest = None
    assert ar.route_asset("hero2", ["knight"], "sprite") is None                       # off: exactly the old behaviour


def test_cut_out_keeps_the_object_and_drops_the_background_and_shadow():
    np = pytest.importorskip("numpy"); pytest.importorskip("skimage"); Image = pytest.importorskip("PIL.Image")
    from conductor.asset_gen.backends.mesh_triposr import cut_out
    a = np.full((200, 200, 3), 245, np.uint8)
    a[150:190, 20:180] = 215                                       # light grey floor shadow
    a[40:150, 70:130] = (150, 90, 40)                              # a brown object
    rgba, cover = cut_out(Image.fromarray(a))
    alpha = np.asarray(rgba)[:, :, 3]
    assert alpha[100, 100] == 255 and alpha[5, 5] == 0 and alpha[170, 100] == 0 and 0.15 < cover < 0.2


@pytest.mark.skipif(os.getenv("PROSPER_RUN_MODELS") != "1", reason="runs real models (downloads weights); set PROSPER_RUN_MODELS=1")
def test_real_models_make_a_sprite_and_an_upright_mesh(tmp_path):
    if not (registry.available("sdxs-512")["ok"] and registry.available("triposr")["ok"]):
        pytest.skip("model packages not installed")
    import numpy as np, trimesh
    s = asset_gen.generate_sprite("a knight portrait", tmp_path, "knight", seed=2)
    assert Path(s["path"]).is_file() and s["size"][0] > 64
    m = asset_gen.generate_mesh("a tall pine tree", tmp_path, "tree", seed=5)
    mesh = trimesh.load(m["path"], force="mesh")
    assert mesh.extents[1] == max(mesh.extents) and len(mesh.faces) <= 20000        # a tree stands: its tallest axis is y
    assert provenance.audit(tmp_path)["ok"] and licenses.scan(tmp_path)["uncovered"] == []


def test_kits3d_pick_records_paths_relative_to_the_picked_folder_even_for_subdir_dot(tmp_path, monkeypatch):
    """Regression: with subdir '.' the licence record lost the first two characters of every file name, so the files looked unlicensed."""
    from conductor.asset_fetcher import kits3d
    kits = tmp_path / "kits"
    kd = kits / "demo-sounds"
    (kd / "sounds").mkdir(parents=True)
    (kd / "sounds" / "click_001.ogg").write_bytes(b"ogg")
    (kd / "sounds" / "boom.ogg").write_bytes(b"ogg")
    (kd / "LICENSE.txt").write_text("CC0")
    (kd / "kit.json").write_text(json.dumps({"slug": "demo-sounds", "kind": "audio", "license": "CC0-1.0", "source": "https://kenney.nl/assets/demo-sounds", "attribution": "Kenney (www.kenney.nl)",
                                             "tags": [], "files": ["sounds/click_001.ogg", "sounds/boom.ogg"]}))
    monkeypatch.setenv("PROSPER_ASSET_KITS_DIR", str(kits))
    monkeypatch.setitem(kits3d.KITS, "demo-sounds", {"kind": "audio", "tags": []})
    dest = tmp_path / "game" / "assets"
    for sub in (".", "audio"):
        r = kits3d.pick("demo-sounds", ["click_001", "boom"], dest, sub)
        assert r["missing"] == []
        rec = json.loads((dest / sub / "licenses.json").read_text())["records"][0]
        assert sorted(rec["paths"]) == ["LICENSE-demo-sounds.txt", "boom.ogg", "click_001.ogg"], (sub, rec["paths"])
    scan = licenses.scan(dest)
    assert scan["uncovered"] == [], scan["uncovered"]

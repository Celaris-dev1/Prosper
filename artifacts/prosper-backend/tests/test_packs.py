"""Pack manifest, versioning, dependency resolution, licensing engine and registry."""
import json
from pathlib import Path

import pytest

from conductor.packs import licenses as L
from conductor.packs import manifest as mf
from conductor.packs import registry as R


# ── semver / ranges ───────────────────────────────────────────────────────

def test_compare_and_bump():
    assert mf.compare("1.2.3", "1.2.4") < 0
    assert mf.compare("2.0.0", "1.99.99") > 0
    assert mf.compare("1.0.0-rc.1", "1.0.0") < 0
    assert mf.compare("1.0.0", "1.0.0") == 0
    assert mf.bump("1.2.3") == "1.2.4"
    assert mf.bump("1.2.3", "minor") == "1.3.0"
    assert mf.bump("1.2.3", "major") == "2.0.0"
    with pytest.raises(ValueError):
        mf.parse_version("1.2")


@pytest.mark.parametrize("v,rng,ok", [
    ("1.4.0", "^1.2.0", True), ("2.0.0", "^1.2.0", False), ("1.1.9", "^1.2.0", False),
    ("1.2.9", "~1.2.0", True), ("1.3.0", "~1.2.0", False),
    ("0.2.5", "^0.2.1", True), ("0.3.0", "^0.2.1", False),
    ("1.0.0", ">=1.0.0 <2.0.0", True), ("2.0.0", ">=1.0.0 <2.0.0", False),
    ("3.0.0", "*", True), ("1.2.3", "1.2.3", True), ("1.2.4", "1.2.3", False),
])
def test_ranges(v, rng, ok):
    assert mf.satisfies(v, rng) is ok


def test_bad_range_term_raises():
    with pytest.raises(ValueError):
        mf.satisfies("1.0.0", "^banana")


# ── manifest validation ───────────────────────────────────────────────────

def _m(**kw):
    base = dict(id="phaser.demo.small", name="Demo", kind="template", engine="phaser")
    base.update(kw)
    return mf.new_manifest(**base)


def test_valid_manifest_has_no_problems():
    assert mf.validate(_m()) == []


def test_validation_catches_each_field():
    assert any("id" in p for p in mf.validate(_m(id="Bad ID")))
    assert any("version" in p or "semver" in p for p in mf.validate(_m(version="one")))
    assert any("kind" in p for p in mf.validate(_m(kind="widget")))
    assert any("engine" in p for p in mf.validate(_m(engine="unity")))
    assert any("verified pack must name the gate" in p for p in mf.validate(_m(verified={"level": "gated", "gate": ""})))
    assert any("requires[0]" in p for p in mf.validate(_m(requires=[{"id": "a.b", "range": "^x"}])))


def test_knobs_validated_and_defaults_checked():
    ok = {"name": "lives", "type": "int", "default": 3, "min": 1, "max": 9}
    assert mf.validate(_m(knobs=[ok])) == []
    assert any("above maximum" in p for p in mf.validate(_m(knobs=[{**ok, "default": 10}])))
    assert any("snake_case" in p for p in mf.validate(_m(knobs=[{**ok, "name": "Lives"}])))
    assert any("duplicate" in p for p in mf.validate(_m(knobs=[ok, ok])))
    assert any("not one of" in p for p in mf.validate(_m(knobs=[{"name": "theme", "type": "choice", "default": "x", "choices": ["a", "b"]}])))
    assert mf.knob_value_problems(ok, 0) and not mf.knob_value_problems(ok, 5)
    assert mf.knob_value_problems({"name": "n", "type": "int"}, True)       # bool is not an int


# ── content hash, drift ───────────────────────────────────────────────────

def test_content_hash_tracks_content_not_manifest(tmp_path):
    (tmp_path / "a.ts").write_text("x")
    h1 = mf.content_hash(tmp_path)
    (tmp_path / mf.MANIFEST).write_text("{}")
    (tmp_path / "SKILL.json").write_text("{}")
    assert mf.content_hash(tmp_path)["hash"] == h1["hash"]
    (tmp_path / "a.ts").write_text("y")
    assert mf.content_hash(tmp_path)["hash"] != h1["hash"]


def test_drift_detected_after_verification(tmp_path):
    (tmp_path / "a.ts").write_text("x")
    m = _m(verified={"level": "gated", "gate": "play", "at": 1, "pipeline": "x", "hash": mf.content_hash(tmp_path)["hash"]})
    assert not mf.drifted(m, tmp_path)
    (tmp_path / "a.ts").write_text("changed")
    assert mf.drifted(m, tmp_path)


# ── dependency resolution ─────────────────────────────────────────────────

def _pk(pid, ver="1.0.0", req=(), engine="phaser", needs=(), provides=()):
    return mf.new_manifest(id=pid, name=pid, version=ver, engine=engine, kind="addon",
                           requires=[{"id": i, "range": r} for i, r in req], needs=list(needs), provides=list(provides))


def test_resolve_orders_dependencies_first():
    packs = {p["id"]: p for p in [_pk("a.host"), _pk("a.mid", req=[("a.host", "^1.0.0")]), _pk("a.top", req=[("a.mid", "*"), ("a.host", "*")])]}
    r = mf.resolve("a.top", packs)
    assert r["problems"] == [] and r["order"] == ["a.host", "a.mid", "a.top"]


def test_resolve_reports_missing_range_and_cycle():
    packs = {p["id"]: p for p in [_pk("a.x", req=[("a.gone", "*")]), _pk("a.y", ver="2.0.0"), _pk("a.z", req=[("a.y", "^1.0.0")]),
                                   _pk("a.c1", req=[("a.c2", "*")]), _pk("a.c2", req=[("a.c1", "*")])]}
    assert any("not installed" in p for p in mf.resolve("a.x", packs)["problems"])
    assert any("requires a.y ^1.0.0, installed 2.0.0" in p for p in mf.resolve("a.z", packs)["problems"])
    assert any("cycle" in p for p in mf.resolve("a.c1", packs)["problems"])


def test_unmet_needs():
    packs = {p["id"]: p for p in [_pk("a.host", provides=["scene"]), _pk("a.boss", needs=["scene", "waveSystem"])]}
    assert mf.unmet_needs(["a.host", "a.boss"], packs) == ["waveSystem"]


# ── licensing ─────────────────────────────────────────────────────────────

@pytest.mark.parametrize("raw,spdx", [
    ("CC0", "CC0-1.0"), ("cc0 1.0", "CC0-1.0"), ("Public Domain", "CC0-1.0"), ("CC-BY 3.0", "CC-BY-3.0"),
    ("CC BY 4.0", "CC-BY-4.0"), ("cc by-sa 4.0", "CC-BY-SA-4.0"), ("CC BY-NC-SA 4.0", "CC-BY-NC-SA-4.0"),
    ("MIT License", "MIT"), ("Apache 2.0", "Apache-2.0"), ("GPL-3.0", "GPL-3.0-only"),
    ("", "LicenseRef-Unknown"), ("wibble", "LicenseRef-Unknown"), (None, "LicenseRef-Unknown"),
])
def test_normalize(raw, spdx):
    assert L.normalize(raw) == spdx


def test_check_policies():
    ok = L.check(["CC0", "CC-BY 3.0", "MIT"])
    assert ok["ok"] and ok["attribution_required"] == ["CC-BY-3.0", "MIT"]
    nc = L.check(["CC-BY-NC 4.0"])
    assert not nc["ok"] and "non-commercial" in nc["blocked"][0]["reason"]
    assert L.check(["CC-BY-NC 4.0"], "noncommercial")["ok"]
    assert not L.check(["GPL-3.0"])["ok"] and L.check(["GPL-3.0"], "open")["ok"]
    assert not L.check(["CC-BY-ND 4.0"])["ok"]
    assert not L.check(["mystery"])["ok"]
    sa = L.check(["CC-BY-SA 4.0"])
    assert sa["ok"] and sa["warnings"]


def _asset_pack(tmp_path, records, files, supplement=None):
    base = tmp_path / "asset_manifest" / "assets"
    (base / "downloaded").mkdir(parents=True)
    for f in files:
        p = base / "downloaded" / f
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(b"png")
    (base / "manifest.json").write_text(json.dumps({"sourced": records}))
    if supplement:
        (base / "licenses.json").write_text(json.dumps(supplement))
    return tmp_path


def _rec(eid, path, lic="CC0", attr="Kenney"):
    return {"entity_id": eid, "local_path": f"assets/downloaded/{path}", "meta_license": lic, "meta_attribution": attr, "meta_pack": "Pack"}


def test_scan_covers_entry_folder_and_flags_orphans(tmp_path):
    root = _asset_pack(tmp_path, [_rec("hero", "hero/hero.png")], ["hero/tile_01.png", "hero/frame2.png", "orphan/x.png"])
    s = L.scan(root)
    assert s["uncovered"] == ["asset_manifest/assets/downloaded/orphan/x.png"]       # renamed/sibling files are covered
    a = L.audit(root)
    assert not a["ok"] and any("no license record" in b["reason"] for b in a["blocked"])


def test_audit_passes_when_everything_has_a_record(tmp_path):
    root = _asset_pack(tmp_path, [_rec("hero", "hero/hero.png")], ["hero/hero.png"])
    a = L.audit(root)
    assert a["ok"] and a["licenses"] == ["CC0-1.0"] and a["uncovered"] == []


def test_supplementary_records_and_confidence(tmp_path):
    sup = {"records": [{"paths": ["asset_manifest/assets/downloaded/extra/*"], "license": "CC0", "pack": "P",
                        "attribution": "Kenney", "confidence": "inferred", "evidence": "same pack"}]}
    root = _asset_pack(tmp_path, [_rec("hero", "hero/hero.png")], ["hero/hero.png", "extra/a.png"], sup)
    a = L.audit(root)
    assert a["ok"] and any("inferred" in w for w in a["warnings"])


def test_unnamed_author_blocks_attribution_license(tmp_path):
    root = _asset_pack(tmp_path, [_rec("bg", "bg/bg.png", "CC-BY 3.0", 'Unknown Artist, "Unknown Asset", CC-BY 3.0, https://x')], ["bg/bg.png"])
    a = L.audit(root)
    assert not a["ok"] and any("author is not named" in b["reason"] for b in a["blocked"])
    ok = _asset_pack(tmp_path / "b", [_rec("bg", "bg/bg.png", "CC-BY 3.0", 'Jane Doe, "BG", CC-BY 3.0, https://x')], ["bg/bg.png"])
    assert L.audit(ok)["ok"]


def test_unmatched_supplement_warns(tmp_path):
    sup = {"records": [{"paths": ["nothing/*"], "license": "CC0", "attribution": "x"}]}
    root = _asset_pack(tmp_path, [_rec("hero", "hero/hero.png")], ["hero/hero.png"], sup)
    assert any("matches no file" in w for w in L.audit(root)["warnings"])


def test_attribution_markdown_groups_by_license():
    md = L.attribution_markdown([
        {"license": "CC0-1.0", "pack": "Kenney Space", "attribution": "Kenney (www.kenney.nl)"},
        {"license": "CC-BY-3.0", "pack": "Bugs", "attribution": "MedicineStorm"}], "Credits")
    assert "# Credits" in md and "attribution required" in md and "MedicineStorm" in md and "Kenney Space" in md


# ── registry ──────────────────────────────────────────────────────────────

@pytest.fixture
def world(tmp_path, monkeypatch):
    seeds, addons, tpl, packs = (tmp_path / n for n in ("seeds", "addons", "tpl", "packs"))
    for d in (seeds, addons, tpl, packs):
        d.mkdir()
    monkeypatch.setattr(R, "SEEDS", seeds)
    monkeypatch.setattr(R, "ADDONS", addons)
    monkeypatch.setattr(R, "PACKS", packs)
    monkeypatch.setenv("PROSPER_SKILL_TEMPLATES_DIR", str(tpl))
    seed = seeds / "phaser__demo__small"
    (seed / "units").mkdir(parents=True)
    (seed / "units" / "main.ts").write_text("a")
    (seed / "SKILL.json").write_text(json.dumps({"platform": "phaser", "genre": "shooter", "scale": "small", "seed_version": 1,
                                                  "quality_score": 10, "name": "Demo"}))
    (addons / "runtime").mkdir()
    (addons / "runtime" / "host.ts").write_text("host")
    ad = addons / "top_down_action" / "boss"
    ad.mkdir(parents=True)
    (ad / "addon.json").write_text(json.dumps({"id": "boss", "title": "Boss", "summary": "s", "needs": ["scene"],
                                               "options": {"default": {"bossHealth": 30, "showBar": True}}}))
    (ad / "index.ts").write_text("export const addon = { needs: ['scene','enemies'] }")
    return tmp_path


def test_discover_synthesizes_manifests(world):
    packs = R.primary(R.discover())
    assert set(packs) == {"phaser.shooter.small", "phaser.addon-host", "phaser.top_down_action.boss"}
    t = packs["phaser.shooter.small"]
    assert t["verified"]["level"] == "perfected" and t["verified"]["gate"] == "legacy" and t["family"] == "top_down_action"
    ad = packs["phaser.top_down_action.boss"]
    assert ad["needs"] == ["enemies", "scene"]                       # index.ts is the source of truth, not addon.json
    assert {k["name"]: k["type"] for k in ad["knobs"]} == {"boss_health": "int", "show_bar": "bool"}
    assert ad["requires"] == [{"id": R.HOST_ID, "range": "^1.0.0"}]


def test_migrate_is_idempotent_and_valid(world):
    first = R.migrate()
    assert first and R.migrate() == []
    assert R.validate_all() == {}


def test_content_change_bumps_version_and_invalidates_verification(world):
    R.migrate()
    seed = world / "seeds" / "phaser__demo__small"
    (seed / "units" / "main.ts").write_text("changed")
    R.migrate()
    m = mf.read(seed)
    assert m["version"] == "1.0.1"
    # the manifest recorded a verification hash that no longer matches -> reported as drift
    m["verified"] = {"level": "gated", "gate": "play", "at": 1, "pipeline": "x", "hash": "0" * 64}
    mf.write(seed, m)
    assert any("drifted" in p for p in R.validate_all().get("phaser.shooter.small", []))


def test_validate_reports_blocked_license_and_unmet_dependency(world):
    R.migrate()
    seed = world / "seeds" / "phaser__demo__small"
    (seed / "units" / "art.png").write_bytes(b"x")                   # an asset with no license record
    probs = R.validate_all()["phaser.shooter.small"]
    assert any("license" in p for p in probs)
    host = world / "addons" / "runtime"
    import shutil
    shutil.rmtree(host)
    assert any("not installed" in p for p in R.validate_all()["phaser.top_down_action.boss"])


def test_installed_copy_of_a_seed_must_match_the_seed_version(world):
    R.migrate()
    tpl = world / "tpl" / "phaser__demo__small"
    tpl.mkdir()
    (tpl / "SKILL.json").write_text((world / "seeds" / "phaser__demo__small" / "SKILL.json").read_text())
    (tpl / "main.ts").write_text("a")
    R.migrate()
    assert R.validate_all() == {}
    seed_m = mf.read(world / "seeds" / "phaser__demo__small")
    seed_m["version"] = "1.2.0"
    mf.write(world / "seeds" / "phaser__demo__small", seed_m)
    assert any("reinstall the seed" in p for p in R.validate_all()["phaser.shooter.small"])


# ── regression runner ─────────────────────────────────────────────────────

from conductor.packs import regress as RG


@pytest.fixture
def logged(world, monkeypatch):
    monkeypatch.setenv("PROSPER_DATA_DIR", str(world / "data"))
    R.migrate()
    return world


def test_play_pass_records_hash_and_raises_level(logged):
    entries = R.discover()
    res = RG.play("phaser.shooter.small", entries, gate=lambda c, m, s: {"verdict": "playable", "detail": "ok"})
    assert res["verdict"] == "playable"
    m = mf.read(logged / "seeds" / "phaser__demo__small")
    assert m["verified"]["gate"] == "play" and m["verified"]["hash"] == m["content"]["hash"] != ""
    assert m["verified"]["level"] == "perfected"                    # a pass never lowers an existing level
    assert RG.history("phaser.shooter.small")[-1]["verdict"] == "playable"


def test_play_fail_logs_and_leaves_verification_alone(logged):
    before = mf.read(logged / "seeds" / "phaser__demo__small")["verified"]
    res = RG.play("phaser.shooter.small", R.discover(), gate=lambda c, m, s: {"verdict": "blank-render", "detail": "black"})
    assert res["verdict"] == "blank-render"
    assert mf.read(logged / "seeds" / "phaser__demo__small")["verified"] == before
    assert RG.history()[-1]["detail"] == "black"


def test_a_crashing_gate_is_a_failure_not_a_pass(logged):
    def boom(c, m, s):
        raise RuntimeError("no browser")
    res = RG.play("phaser.shooter.small", R.discover(), gate=boom)
    assert res["verdict"] == "harness-error" and "no browser" in res["detail"]


def test_gate_gets_a_scratch_copy_not_the_pack(logged):
    seen = {}
    def gate(content, m, scratch):
        seen["scratch"] = scratch
        seen["content"] = content
        (scratch / "junk.txt").write_text("x")
        return {"verdict": "playable"}
    RG.play("phaser.shooter.small", R.discover(), gate=gate)
    assert not seen["scratch"].exists()                              # cleaned up
    assert not (seen["content"] / "junk.txt").exists()


def test_only_templates_are_played(logged):
    assert RG.play("phaser.top_down_action.boss", R.discover(), gate=lambda *a: {"verdict": "playable"})["verdict"] == "skipped"
    assert RG.play("nope.nothing", R.discover())["verdict"] == "missing"
    res = RG.play_all(gate=lambda c, m, s: {"verdict": "playable"})
    assert [r["id"] for r in res] == ["phaser.shooter.small"]


def test_static_separates_new_known_and_stale(logged, monkeypatch):
    seed = logged / "seeds" / "phaser__demo__small"
    (seed / "units" / "art.png").write_bytes(b"x")                    # an unlicensed asset
    R.migrate()
    monkeypatch.setattr(RG, "known_issues", lambda: {})
    assert "phaser.shooter.small" in RG.static()["new"]
    monkeypatch.setattr(RG, "known_issues", lambda: {"phaser.shooter.small": ["art.png"]})
    r = RG.static()
    assert not r["new"] and "phaser.shooter.small" in r["known"]
    (seed / "units" / "art.png").unlink()
    R.migrate()
    monkeypatch.setattr(RG, "known_issues", lambda: {"phaser.shooter.small": ["art.png"]})
    assert RG.static()["stale_known"] == {"phaser.shooter.small": ["art.png"]}


def test_real_packs_have_no_new_problems():
    """CI gate over the repository's own packs: schema, dependencies, licenses, version bumps, drift."""
    r = RG.static()
    assert r["new"] == {}, f"new pack problems: {r['new']}"
    assert r["stale_known"] == {}, f"remove from known_issues.json: {r['stale_known']}"


def test_failing_run_is_recorded_on_the_manifest_and_cleared_by_a_pass(logged):
    seed = logged / "seeds" / "phaser__demo__small"
    RG.play("phaser.shooter.small", R.discover(), gate=lambda c, m, s: {"verdict": "blank-render", "detail": "black"})
    f = mf.read(seed)["failing"]
    assert f["verdict"] == "blank-render" and f["hash"] == mf.read(seed)["content"]["hash"]
    RG.play("phaser.shooter.small", R.discover(), gate=lambda c, m, s: {"verdict": "playable"})
    assert "failing" not in mf.read(seed)


def test_config_json_and_declared_knobs_must_agree(tmp_path):
    (tmp_path / "asset_manifest").mkdir()
    cfg = tmp_path / "asset_manifest" / "config.json"
    knobs = [{"name": "laps", "key": "laps", "type": "int", "default": 3, "min": 1, "max": 10},
             {"name": "difficulty", "key": "difficulty", "type": "choice", "default": "normal", "choices": ["easy", "normal", "hard"]}]
    m = mf.new_manifest(id="threejs.x.small", name="x", kind="template", engine="threejs", knobs=knobs)
    e = R.Entry(manifest=m, dir=tmp_path, content=tmp_path, origin="seed")
    cfg.write_text(json.dumps({"id": "x", "laps": 3, "difficulty": "normal"}))
    assert R.knob_config_problems(e) == []
    cfg.write_text(json.dumps({"id": "x", "laps": 30, "difficulty": "normal", "extra": 1}))
    probs = " | ".join(R.knob_config_problems(e))
    assert "extra" in probs and "laps" in probs
    cfg.write_text(json.dumps({"id": "x", "laps": 3}))
    assert "difficulty" in " | ".join(R.knob_config_problems(e))

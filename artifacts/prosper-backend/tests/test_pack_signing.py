"""Pack signing and the store index: fail-closed verification, tamper detection, entitlements, the signed index, the CLI."""
import json
import shutil
from pathlib import Path

import pytest

from conductor.packs import manifest as mf, registry, signing, store


@pytest.fixture(scope="module")
def keys():
    return signing.keygen()


@pytest.fixture
def pack():
    m = mf.new_manifest(id="phaser.demo.small", name="Demo", kind="template", engine="phaser", family="grid_puzzle", scale="small", version="1.2.0",
                        content={"hash": "ab" * 32, "files": 3, "bytes": 10}, license={"code": "LicenseRef-Proprietary", "assets": ["CC0-1.0"]})
    return m


def test_sign_then_verify_ok(keys, pack):
    pack["signature"] = signing.sign(pack, keys[0])
    assert pack["signature"]["alg"] == "ed25519" and pack["signature"]["key_id"] == signing.key_id(keys[1])
    assert signing.verify(pack, keys[1], actual_hash=pack["content"]["hash"]) == {"ok": True, "reason": ""}


@pytest.mark.parametrize("change", [
    lambda m: m.update(version="9.9.9"),
    lambda m: m["content"].update(hash="cd" * 32),
    lambda m: m["license"].update(assets=["CC-BY-NC-4.0"]),
    lambda m: m.update(store={"price_usd": 0, "tier": "free"}),          # downgrading the tier after signing is tampering
    lambda m: m.update(requires=[{"id": "x.y", "range": "*"}]),
])
def test_any_change_to_what_was_signed_fails(keys, pack, change):
    pack["store"] = {"price_usd": 9, "tier": "pro"}
    pack["signature"] = signing.sign(pack, keys[0])
    change(pack)
    r = signing.verify(pack, keys[1])
    assert not r["ok"] and "changed after signing" in r["reason"], r


def test_changed_files_fail_even_with_a_valid_signature(keys, pack):
    pack["signature"] = signing.sign(pack, keys[0])
    r = signing.verify(pack, keys[1], actual_hash="ff" * 32)
    assert not r["ok"] and "files on disk" in r["reason"]


def test_verification_fails_closed(keys, pack, monkeypatch, tmp_path):
    monkeypatch.delenv("PROSPER_PACK_PUBLIC_KEY", raising=False)
    monkeypatch.setattr(signing, "EMBEDDED_PUBLIC", tmp_path / "none.pem")
    assert signing.verify(pack, keys[1]) == {"ok": False, "reason": "not signed"}
    pack["signature"] = signing.sign(pack, keys[0])
    assert "no public key" in signing.verify(pack, None)["reason"]
    other = signing.keygen()[1]
    assert "different key" in signing.verify(pack, other)["reason"]
    pack["signature"]["alg"] = "rsa"
    assert "unsupported" in signing.verify(pack, keys[1])["reason"]
    pack["signature"] = {"alg": "ed25519", "key_id": signing.key_id(keys[1]), "sig": "not base64 !!"}
    assert not signing.verify(pack, keys[1])["ok"]


def test_public_key_can_come_from_the_environment_as_text_or_a_path(keys, pack, monkeypatch, tmp_path):
    pack["signature"] = signing.sign(pack, keys[0])
    monkeypatch.setenv("PROSPER_PACK_PUBLIC_KEY", keys[1].decode())
    assert signing.verify(pack)["ok"]
    f = tmp_path / "pub.pem"
    f.write_bytes(keys[1])
    monkeypatch.setenv("PROSPER_PACK_PUBLIC_KEY", str(f))
    assert signing.verify(pack)["ok"]


def test_manifest_validation_knows_store_and_signature(keys, pack):
    assert mf.validate(pack) == []
    pack["store"] = {"price_usd": -1, "tier": "gold"}
    assert len(mf.validate(pack)) == 2
    pack["store"] = {"price_usd": 4.99, "tier": "pro", "sku": "demo"}
    pack["signature"] = {"alg": "ed25519"}
    assert any("signature must be" in e for e in mf.validate(pack))
    pack["signature"] = signing.sign(pack, keys[0])
    assert mf.validate(pack) == []


def test_entitlements():
    free, pro, studio = {"store": {}}, {"store": {"tier": "pro", "price_usd": 5}}, {"store": {"tier": "studio"}}
    assert store.entitled(free, None)["ok"] and store.entitled(free, "free")["ok"]
    assert not store.entitled(pro, "free")["ok"] and "needs the pro tier" in store.entitled(pro, None)["reason"]
    assert store.entitled(pro, "pro")["ok"] and store.entitled(pro, "studio")["ok"] and not store.entitled(studio, "pro")["ok"]
    assert not store.entitled({"store": {"tier": "gold"}}, "studio")["ok"] and not store.entitled(free, "platinum")["ok"]
    assert store.terms({}) == {"price_usd": 0, "tier": "free", "sku": ""}


def test_index_lists_packs_skips_failing_and_is_signed(keys, pack):
    bad = mf.new_manifest(id="phaser.bad.small", name="Bad", engine="phaser", scale="small", failing={"verdict": "blank-render"})
    unverified = mf.new_manifest(id="phaser.raw.small", name="Raw", engine="phaser", scale="small")
    pack["verified"] = {"level": "gated", "gate": "play", "at": 5, "pipeline": "", "hash": "ab" * 32}
    pack["store"] = {"price_usd": 3, "tier": "pro"}
    idx = store.build_index([pack, bad, unverified], keys[0])
    assert [p["id"] for p in idx["packs"]] == ["phaser.demo.small", "phaser.raw.small"] and idx["count"] == 2
    assert [p["id"] for p in store.build_index([pack, bad, unverified], keys[0], only_verified=True)["packs"]] == ["phaser.demo.small"]
    e = idx["packs"][0]
    assert e["store"] == {"price_usd": 3, "tier": "pro", "sku": ""} and e["verified"]["gate"] == "play" and e["version"] == "1.2.0"
    assert store.verify_index(idx, keys[1])["ok"]
    idx["packs"][0]["store"]["price_usd"] = 0                                  # a client must not be able to cheat the listing
    assert not store.verify_index(idx, keys[1])["ok"]
    assert "not signed" in store.verify_index(store.build_index([pack]), keys[1])["reason"]


def test_cli_keygen_sign_verify_and_stale_signature(tmp_path, monkeypatch):
    """Sign a real seed pack, verify it, change a file, and see both verify and `validate` flag it. Works on a scratch copy of one seed."""
    from conductor.packs.__main__ import main
    seeds = tmp_path / "seeds"
    seed = seeds / "phaser__demo__small"
    (seed / "units").mkdir(parents=True)
    (seed / "units" / "index.html").write_text("<html></html>")
    (seed / "SKILL.json").write_text(json.dumps({"platform": "phaser", "genre": "puzzle", "scale": "small", "name": "Demo", "description": "demo"}))
    monkeypatch.setattr(registry, "SEEDS", seeds)
    monkeypatch.setattr(registry, "ADDONS", tmp_path / "noaddons")
    monkeypatch.setattr(registry, "PACKS", tmp_path / "nopacks")
    monkeypatch.setattr(registry, "templates_dir", lambda: tmp_path / "noinstalled")
    monkeypatch.delenv("PROSPER_PACK_SOURCES", raising=False)
    registry.migrate()
    assert main(["keygen", "--out", str(tmp_path / "keys")]) == 0
    priv, pub = str(tmp_path / "keys/pack_signing_private.pem"), str(tmp_path / "keys/pack_signing_public.pem")
    pid = next(iter(registry.primary(registry.discover())))
    assert main(["sign", pid, "--key", priv]) == 0
    assert main(["verify", pid, "--pub", pub]) == 0
    assert main(["index", "--out", str(tmp_path / "index.json"), "--key", priv]) == 0
    idx = json.loads((tmp_path / "index.json").read_text())
    assert store.verify_index(idx, Path(pub).read_bytes())["ok"] and idx["packs"][0]["signed"]
    (seed / "units" / "index.html").write_text("<html>tampered</html>")
    assert main(["verify", pid, "--pub", pub]) == 1
    assert any("signature is stale" in p for ps in registry.validate_all().values() for p in ps)

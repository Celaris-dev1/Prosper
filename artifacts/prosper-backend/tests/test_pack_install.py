"""The installer refuses everything that should be refused, and copies atomically when it should not."""
import json
import shutil
from pathlib import Path

import pytest

from conductor.packs import manifest as mf, registry, signing, store
from conductor.packs.install import install


@pytest.fixture(scope="module")
def keys():
    return signing.keygen()


@pytest.fixture
def env(tmp_path, monkeypatch):
    monkeypatch.setattr(registry, "SEEDS", tmp_path / "noseeds")
    monkeypatch.setattr(registry, "ADDONS", tmp_path / "noaddons")
    monkeypatch.setattr(registry, "templates_dir", lambda: tmp_path / "noinstalled")
    monkeypatch.delenv("PROSPER_PACK_SOURCES", raising=False)
    dest = tmp_path / "packs"
    monkeypatch.setattr(registry, "PACKS", dest)
    return dest


def make(tmp_path: Path, name="demo", version="1.0.0", assets=("CC0-1.0",), store_terms=None, requires=(), priv=None, files=None) -> Path:
    d = tmp_path / f"src_{name}_{version}"
    shutil.rmtree(d, ignore_errors=True)
    d.mkdir(parents=True)
    for rel, txt in (files or {"index.html": "<html>hi</html>", "data/level.json": "{}"}).items():
        (d / rel).parent.mkdir(parents=True, exist_ok=True)
        (d / rel).write_text(txt)
    m = mf.new_manifest(id=f"phaser.{name}.small", name=name.title(), kind="template", engine="phaser", family="grid_puzzle", scale="small", version=version,
                        requires=list(requires), license={"code": "LicenseRef-Proprietary", "assets": list(assets)}, content=mf.content_hash(d))
    if store_terms:
        m["store"] = store_terms
    if priv:
        m["signature"] = signing.sign(m, priv)
    mf.write(d, m)
    return d


def test_a_free_unsigned_pack_installs_and_a_second_install_changes_nothing(tmp_path, env):
    src = make(tmp_path)
    r = install(src, dest_root=env)
    assert r["ok"] and not r["unchanged"] and (env / "template" / "phaser__demo__small" / "index.html").is_file()
    assert (env / "template" / "phaser__demo__small" / mf.MANIFEST).is_file() and not list(env.glob("**/.*staging"))
    assert install(src, dest_root=env)["unchanged"] is True


def test_modified_files_are_refused(tmp_path, env):
    src = make(tmp_path)
    (src / "index.html").write_text("<html>evil</html>")
    r = install(src, dest_root=env)
    assert not r["ok"] and "content hash" in r["reason"] and not env.exists()


def test_a_paid_pack_needs_a_valid_signature_and_the_right_tier(tmp_path, env, keys):
    terms = {"price_usd": 9, "tier": "pro"}
    unsigned = make(tmp_path, "paid", store_terms=terms)
    r = install(unsigned, user_tier="pro", public_key=keys[1], dest_root=env)
    assert not r["ok"] and r["stage"] == "signature" and "not signed" in r["reason"]
    signed = make(tmp_path, "paid2", store_terms=terms, priv=keys[0])
    assert install(signed, user_tier="free", public_key=keys[1], dest_root=env)["stage"] == "entitlement"
    assert install(signed, user_tier=None, public_key=keys[1], dest_root=env)["stage"] == "entitlement"
    ok = install(signed, user_tier="pro", public_key=keys[1], dest_root=env)
    assert ok["ok"] and ok["paid"]
    assert install(signed, user_tier="studio", public_key=keys[1], dest_root=env)["unchanged"]


def test_a_signature_from_another_key_is_refused_even_on_a_free_pack(tmp_path, env, keys):
    mallory = signing.keygen()
    src = make(tmp_path, "free", priv=mallory[0])
    r = install(src, public_key=keys[1], dest_root=env)
    assert not r["ok"] and r["stage"] == "signature" and "different key" in r["reason"]


def test_price_edited_after_signing_is_caught(tmp_path, env, keys):
    src = make(tmp_path, "cheap", store_terms={"price_usd": 20, "tier": "pro"}, priv=keys[0])
    m = mf.read(src)
    m["store"] = {"price_usd": 0, "tier": "free"}                                   # a pirate "makes it free"
    mf.write(src, m)
    r = install(src, user_tier="free", public_key=keys[1], dest_root=env)
    assert not r["ok"] and r["stage"] == "signature"


def test_require_signed_makes_free_unsigned_packs_fail(tmp_path, env, keys):
    src = make(tmp_path, "plain")
    assert install(src, require_signed=True, public_key=keys[1], dest_root=env)["stage"] == "signature"
    assert install(make(tmp_path, "plain2", priv=keys[0]), require_signed=True, public_key=keys[1], dest_root=env)["ok"]


def test_blocked_licences_are_refused(tmp_path, env):
    r = install(make(tmp_path, "nc", assets=("CC-BY-NC-4.0",)), dest_root=env)
    assert not r["ok"] and r["stage"] == "licence" and "non-commercial" in r["reason"]


def test_dependencies_must_be_installed_in_range(tmp_path, env):
    dep = [{"id": "phaser.base.small", "range": "^1.0.0"}]
    r = install(make(tmp_path, "needs", requires=dep), dest_root=env)
    assert not r["ok"] and r["stage"] == "dependency" and "not installed" in r["reason"]
    assert install(make(tmp_path, "base", version="2.0.0"), dest_root=env)["ok"]
    r = install(make(tmp_path, "needs2", requires=dep), dest_root=env)
    assert r["stage"] == "dependency" and "2.0.0 is installed" in r["reason"]
    assert install(make(tmp_path, "needs3", requires=[{"id": "phaser.base.small", "range": "^2.0.0"}]), dest_root=env)["ok"]


def test_no_downgrades_but_upgrades_replace_the_old_copy(tmp_path, env):
    assert install(make(tmp_path, "up", version="1.2.0", files={"index.html": "v12"}), dest_root=env)["ok"]
    r = install(make(tmp_path, "up", version="1.1.0", files={"index.html": "v11"}), dest_root=env)
    assert not r["ok"] and r["stage"] == "version" and "downgrade" in r["reason"]
    assert install(make(tmp_path, "up", version="1.3.0", files={"index.html": "v13"}), dest_root=env)["ok"]
    assert (env / "template" / "phaser__up__small" / "index.html").read_text() == "v13"


def test_a_folder_without_a_manifest_or_with_an_invalid_one_is_refused(tmp_path, env):
    (tmp_path / "empty").mkdir()
    assert "no pack.json" in install(tmp_path / "empty", dest_root=env)["reason"]
    src = make(tmp_path, "badm")
    m = mf.read(src); m["store"] = {"price_usd": -5}; mf.write(src, m)
    assert "invalid manifest" in install(src, dest_root=env)["reason"]


def test_cli_install(tmp_path, env, keys, capsys):
    from conductor.packs.__main__ import main
    pub = tmp_path / "pub.pem"; pub.write_bytes(keys[1])
    src = make(tmp_path, "cli", store_terms={"price_usd": 1, "tier": "pro"}, priv=keys[0])
    assert main(["install", str(src), "--tier", "free", "--pub", str(pub), "--to", str(env)]) == 1
    assert "REFUSED" in capsys.readouterr().out
    assert main(["install", str(src), "--tier", "pro", "--pub", str(pub), "--to", str(env)]) == 0
    assert "installed phaser.cli.small" in capsys.readouterr().out

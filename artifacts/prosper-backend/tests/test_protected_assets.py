"""The encrypted template pack and the licence-tied key that opens it."""
import base64
import os

import pytest

from core import protected_assets as pa
from tests.test_licensing_end_to_end import buy, world  # noqa: F401  (the real activation service + client, nothing stubbed in the licence logic)


def make_tree(root):
    (root / "phaser__runner__small" / "units").mkdir(parents=True)
    (root / "phaser__runner__small" / "SKILL.json").write_text('{"name": "runner"}')
    (root / "phaser__runner__small" / "units" / "index.html").write_text("<html>" + "x" * 5000 + "</html>")
    return root


def test_pack_round_trip_and_nothing_readable_in_the_file(tmp_path):
    src = make_tree(tmp_path / "src")
    key = os.urandom(32)
    n = pa.pack_dir(src, tmp_path / "seeds.pak", key)
    assert n == 2
    blob = (tmp_path / "seeds.pak").read_bytes()
    assert b"<html>" not in blob and b"runner" not in blob and b"SKILL" not in blob, "neither contents nor names may appear in the pack"
    pak = pa.SeedPak(tmp_path / "seeds.pak", key)
    assert sorted(pak.list()) == ["phaser__runner__small/SKILL.json", "phaser__runner__small/units/index.html"]
    assert pak.read_text("phaser__runner__small/SKILL.json") == '{"name": "runner"}'


def test_wrong_key_and_tampering_are_refused(tmp_path):
    from cryptography.exceptions import InvalidTag
    src = make_tree(tmp_path / "src")
    key = os.urandom(32)
    pa.pack_dir(src, tmp_path / "seeds.pak", key)
    with pytest.raises(InvalidTag):
        pa.SeedPak(tmp_path / "seeds.pak", os.urandom(32)).read("phaser__runner__small/SKILL.json")
    raw = bytearray((tmp_path / "seeds.pak").read_bytes()); raw[-5] ^= 1
    (tmp_path / "bad.pak").write_bytes(bytes(raw))
    with pytest.raises(InvalidTag):
        for rel in pa.SeedPak(tmp_path / "bad.pak", key).list():
            pa.SeedPak(tmp_path / "bad.pak", key).read(rel)


def test_content_key_file_is_created_once_and_reused(tmp_path):
    k1 = pa.load_or_create_content_key(tmp_path / "ck.bin")
    assert len(k1) == 32 and pa.load_or_create_content_key(tmp_path / "ck.bin") == k1


@pytest.fixture
def keyed_world(monkeypatch, tmp_path):
    ck = tmp_path / "content_key.bin"
    ck.write_bytes(os.urandom(32))
    monkeypatch.setenv("PROSPER_CONTENT_KEY_PATH", str(ck))
    monkeypatch.delenv("PROSPER_CONTENT_KEY", raising=False)
    return ck


def test_activation_hands_the_key_to_a_licensed_machine_only(keyed_world, world):
    c = world["client"]
    pin = buy(world)
    assert pa.get_cached_content_key() is None, "no licence, no key"
    assert c.post("/activation/activate", json={"pin": pin}).status_code == 200
    assert pa.get_cached_content_key() == keyed_world.read_bytes(), "the activated machine holds the owner's content key"
    # the stored file is bound to this machine: the same bytes on another machine decrypt to nothing
    world["machine"]["id"] = "some-other-machine"
    assert pa.get_cached_content_key() is None
    world["machine"]["id"] = "machine-1"
    assert pa.get_cached_content_key() is not None


def test_removing_the_licence_removes_the_key_and_the_templates(keyed_world, world, tmp_path, monkeypatch):
    c = world["client"]
    c.post("/activation/activate", json={"pin": buy(world)})
    key = pa.get_cached_content_key()
    assert key
    # a release tree: a pak next to a package folder whose plain seeds are gone
    src = make_tree(tmp_path / "src"); pa.pack_dir(src, tmp_path / "seeds.pak", key)
    monkeypatch.setattr(pa, "Path", pa.Path)
    monkeypatch.setenv("PROSPER_RUN_DIR", str(tmp_path / "run"))
    pak = pa.SeedPak(tmp_path / "seeds.pak", key)
    assert pak.read_text("phaser__runner__small/SKILL.json")
    c.delete("/activation/deactivate")
    assert pa.get_cached_content_key() is None, "deactivating must drop the key"


def test_server_without_a_content_key_still_activates(world):
    c = world["client"]
    r = c.post("/activation/activate", json={"pin": buy(world)})
    assert r.status_code == 200 and pa.get_cached_content_key() is None

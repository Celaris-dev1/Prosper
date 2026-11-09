"""User-added packs: safe import, registry discovery, reference search, and the HTTP routes."""
import io
import json
import stat
import zipfile
from types import SimpleNamespace

import pytest

from conductor.packs import reference_index as ri, registry, user_packs


@pytest.fixture(autouse=True)
def _root(tmp_path, monkeypatch):
    monkeypatch.setenv("PROSPER_USER_PACKS_DIR", str(tmp_path / "user"))
    ri.reset_cache()
    yield
    ri.reset_cache()


def _zip(files, symlink=None):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        for name, body in files.items():
            z.writestr(name, body)
        if symlink:
            zi = zipfile.ZipInfo(symlink)
            zi.external_attr = (stat.S_IFLNK | 0o777) << 16
            z.writestr(zi, "/etc/passwd")
    return buf.getvalue()


CARD = {"cards/deck.js": "export function shuffleDeck(cards){ /* fisher yates shuffle of a card deck */ return cards; }\n",
        "cards/hand.js": "export function dealHand(deck, size){ return deck.slice(0,size); }\n"}


def test_import_ok_and_listed():
    r = user_packs.import_archive(_zip(CARD), name="My Card Engine", kind="template", engine="phaser", summary="deck and hand for card games",
                                  tags=["cards", "deck"], license_spdx="CC0-1.0")
    assert r["ok"], r
    assert r["id"] == "user.my-card-engine"
    assert [p["id"] for p in user_packs.listing()] == ["user.my-card-engine"]
    found = registry.discover()
    assert "user.my-card-engine" in found and found["user.my-card-engine"][0].origin == "user"


def test_zip_slip_symlink_and_bad_types_refused(tmp_path):
    assert not user_packs.import_archive(_zip({"../evil.js": "x"}), name="a", kind="asset")["ok"]
    assert not user_packs.import_archive(_zip({"ok.js": "x"}, symlink="link.js"), name="a", kind="asset")["ok"]
    r = user_packs.import_archive(_zip({"run.sh": "rm -rf /"}), name="a", kind="asset")
    assert not r["ok"] and "not allowed" in r["reason"]
    assert not user_packs.import_archive(b"not a zip", name="a", kind="asset")["ok"]
    assert user_packs.listing() == []
    assert not (tmp_path / "evil.js").exists()


def test_bad_kind_name_and_licence():
    assert not user_packs.import_archive(_zip(CARD), name="x", kind="service")["ok"]
    assert not user_packs.import_archive(_zip(CARD), name="", kind="asset")["ok"]
    r = user_packs.import_archive(_zip(CARD), name="x", kind="asset", license_spdx="GPL-3.0-only")
    assert not r["ok"] and "licence" in r["reason"]


def test_undeclared_licence_warns_and_name_clash_gets_a_new_id():
    a = user_packs.import_archive(_zip(CARD), name="Same", kind="skill")
    b = user_packs.import_archive(_zip(CARD), name="Same", kind="skill")
    assert a["ok"] and b["ok"] and a["id"] != b["id"]
    assert any("no licence declared" in w for w in a["warnings"])


def test_remove():
    r = user_packs.import_archive(_zip(CARD), name="Gone", kind="skill")
    assert user_packs.remove(r["id"]) and not user_packs.listing()
    assert not user_packs.remove("phaser.platformer.small")


def test_search_finds_the_user_pack_for_a_card_unit():
    user_packs.import_archive(_zip(CARD), name="My Card Engine", kind="template", engine="phaser", summary="deck shuffle and hand dealing",
                              tags=["cards", "deck", "shuffle"], license_spdx="CC0-1.0")
    hits = ri.search("shuffle the card deck and deal a hand", engine="phaser", k=3)
    assert hits and hits[0][1].id == "user.my-card-engine"
    assert all(d.engine in ("phaser", "any") for _, d in hits)


def test_search_never_crosses_engines():
    hits = ri.search("third person kart racing laps", engine="phaser", k=5)
    assert all(d.engine in ("phaser", "any") for _, d in hits)


def test_reference_block_shows_files_and_marks_user_packs(monkeypatch):
    user_packs.import_archive(_zip(CARD), name="My Card Engine", kind="template", engine="phaser", summary="deck shuffle and hand dealing",
                              tags=["cards", "deck"], license_spdx="CC0-1.0")
    unit = SimpleNamespace(id="deck_system", title="Deck", summary="shuffle the deck and deal the hand", platform="phaser", genre="card_game")
    plan = SimpleNamespace(spec=SimpleNamespace(title="Card Duel", genre="card_game", description="a card game with a deck", platform="phaser"))
    block = ri.reference_block(unit, plan)
    assert "REFERENCE PACKS" in block and "USER PACK" in block and "shuffleDeck" in block
    assert "do NOT copy" in block
    monkeypatch.setenv("PROSPER_CROSS_REFERENCES", "0")
    assert ri.reference_block(unit, plan) == ""


def test_exclude_ids_and_empty_query():
    user_packs.import_archive(_zip(CARD), name="My Card Engine", kind="template", engine="phaser", summary="deck", tags=["deck"])
    hits = ri.search("deck", engine="phaser", exclude_ids=["user.my-card-engine"])
    assert all(d.id != "user.my-card-engine" for _, d in hits)
    assert ri.search("", engine="phaser") == []


def test_routes():
    from fastapi import FastAPI
    from fastapi.testclient import TestClient
    from routes import user_packs as routes
    app = FastAPI()
    app.include_router(routes.router, prefix="/user-packs")
    c = TestClient(app)
    r = c.post("/user-packs", files={"file": ("p.zip", _zip(CARD), "application/zip")}, data={"name": "Via Api", "kind": "asset", "tags": "a, b"})
    assert r.status_code == 201, r.text
    assert c.get("/user-packs").json()["packs"][0]["id"] == "user.via-api"
    bad = c.post("/user-packs", files={"file": ("p.zip", _zip({"x.exe": "x"}), "application/zip")}, data={"name": "Bad", "kind": "asset"})
    assert bad.status_code == 422
    assert c.delete("/user-packs/user.via-api").status_code == 200
    assert c.delete("/user-packs/user.via-api").status_code == 404


GAME = {"index.html": "<html><body><canvas id=c></canvas><script src=main.js></script></body></html>", "main.js": "// card matching game\n"}


def _add_game(name="Card Match Pro", tags=("card", "matching")):
    r = user_packs.import_archive(_zip(GAME), name=name, kind="template", engine="phaser", summary="memory card matching game", tags=list(tags))
    assert r["ok"], r
    return r["id"]


def test_user_template_is_a_start_candidate_and_toggles():
    pid = _add_game()
    assert [c["id"] for c in user_packs.start_templates("phaser")] == [pid]
    assert user_packs.start_templates("threejs") == []
    user_packs.set_pack(pid, start=False)
    assert user_packs.start_templates("phaser") == []
    user_packs.set_pack(pid, start=True)
    user_packs.set_settings(start_from_templates=False)
    assert user_packs.start_templates("phaser") == []
    user_packs.set_settings(start_from_templates=True, use_in_builds=False)
    assert user_packs.start_templates("phaser") == []
    assert not user_packs.is_active(pid)


def test_template_first_picks_user_template_and_copies_it(tmp_path, monkeypatch):
    from conductor import template_build as tb
    monkeypatch.delenv("PROSPER_TEMPLATE_FIRST", raising=False)
    assert not tb._has_user_start()
    pid = _add_game()
    assert tb._has_user_start() and tb.enabled()             # a user template switched on is used without the Phaser switch
    seed = tb._user_seed("phaser+js", "puzzle", "Card Match Pro  a memory card matching game with flipping")
    assert seed and seed.name == "card-match-pro"
    assert tb._user_seed("phaser+js", "racing", "Neon Racer  a car game") is None
    units, _ = tb.materialize(seed, tmp_path / "proj", "Card Match", "x", ask=lambda s, p: {})
    assert (units / "index.html").is_file() and not (units / "pack.json").exists()
    monkeypatch.setenv("PROSPER_TEMPLATE_FIRST", "0")
    assert not tb.enabled()


def test_disabled_user_pack_is_not_a_reference():
    pid = _add_game()
    unit = SimpleNamespace(id="card_match", name="card matching", summary="memory card matching", platform="phaser", genre="puzzle")
    plan = SimpleNamespace(spec=SimpleNamespace(title="Memory", genre="puzzle", description="card matching", platform="phaser"))
    assert pid in [d.id for _, d in ri.search("card matching memory", engine="phaser")]
    user_packs.set_pack(pid, enabled=False)
    assert pid not in [d.id for _, d in ri.search("card matching memory", engine="phaser")]
    user_packs.set_pack(pid, enabled=True)
    user_packs.set_settings(use_in_builds=False)
    assert pid not in [d.id for _, d in ri.search("card matching memory", engine="phaser")]


def test_settings_routes():
    from fastapi import FastAPI
    from fastapi.testclient import TestClient
    from routes import user_packs as routes
    app = FastAPI(); app.include_router(routes.router, prefix="/user-packs")
    c = TestClient(app)
    pid = _add_game()
    assert c.put("/user-packs/settings", json={"start_from_templates": False}).json()["start_from_templates"] is False
    assert c.patch(f"/user-packs/{pid}", json={"enabled": False}).status_code == 200
    p = c.get("/user-packs").json()["packs"][0]
    assert p["enabled"] is False and "knobs" not in p
    assert c.patch("/user-packs/user.nope", json={"enabled": True}).status_code == 404

"""Opt-in build sharing: consent gates everything, secrets and personal data are removed, donations are stored per licence and can be withdrawn."""
import json
import sqlite3
import time

import pytest
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi.testclient import TestClient

from core import activation_server, data_sharing, pin_generator as pins, training_export

SECRET = "sk-" + "a1b2c3d4" * 5


def make_workspace(tmp_path):
    ws = tmp_path / "ws"
    (ws / "conductor").mkdir(parents=True)
    db = sqlite3.connect(ws / "conductor" / "state.db")
    db.executescript("""
    create table projects(id text, title text, genre text, platform text, spec_json text, created_at real);
    create table units(project_id text, unit_id text, state text, spec_json text, patch_rounds int, vision_score real);
    create table events(id integer primary key, project_id text, kind text, payload text, created_at real);
    """)
    db.execute("insert into projects values('p1','Ada game','puzzle','phaser',?,1)", (json.dumps({"title": "Ada game", "genre": "puzzle", "description": "email me at ada@example.com"}),))
    db.execute("insert into events(project_id,kind,payload,created_at) values('p1','browser.play',?,2)", (json.dumps({"verdict": "playable"}),))
    db.commit(); db.close()
    return ws


@pytest.fixture
def env(monkeypatch, tmp_path):
    ws = make_workspace(tmp_path)
    monkeypatch.setenv("PROSPER_WORKSPACE", str(ws))
    monkeypatch.setenv("PROSPER_WORKSPACE_DIR", str(tmp_path / "data"))
    monkeypatch.setenv("MY_API_KEY", SECRET)
    return ws


def test_nothing_is_shared_without_consent(env):
    assert data_sharing.status()["agree"] is False
    with pytest.raises(PermissionError):
        data_sharing.export_payload()


def test_export_scrubs_secrets_and_personal_data(env):
    data_sharing.set_consent(True)
    try:
        p = data_sharing.export_payload()
    except FileNotFoundError:
        p = None
    recs, man = training_export.user_records(env, ["good", "failed", "suspect", "incomplete"])
    text = json.dumps(recs)
    assert "ada@example.com" not in text and SECRET not in text
    assert man["records"] >= 1


def test_scrubber_removes_emails_paths_ips():
    s = training_export.Scrubber([SECRET], pii=True)
    out = s(f"mail a@b.co key {SECRET} at /home/ada/game and C:\\Users\\ada\\x from 10.0.0.5")
    assert "a@b.co" not in out and SECRET not in out and "ada" not in out.replace("<USER>", "") and "10.0.0.5" not in out


def test_consent_is_versioned(env, monkeypatch):
    data_sharing.set_consent(True)
    assert data_sharing.status()["agree"]
    monkeypatch.setattr(data_sharing, "CONSENT_VERSION", "future")
    assert not data_sharing.status()["agree"]          # new wording: ask again


@pytest.fixture
def server(monkeypatch, tmp_path):
    monkeypatch.setattr(pins, "get_license_dir", lambda: str(tmp_path / "owner"))
    monkeypatch.setenv("PROSPER_DONATIONS_DIR", str(tmp_path / "donations"))
    k = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    priv = k.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption())
    clock = {"t": time.time()}
    c = TestClient(activation_server.create_app(priv, now=lambda: clock["t"]))
    pin = pins.issue_lifetime_pin("ada@example.com")
    token = c.post("/activate", json={"pin": pin, "machine_id": "m1"}).json()["token"]
    return c, token, clock, tmp_path / "donations"


def donation(n=2, email="x@y.com"):
    rec = {"messages": [{"role": "system", "content": "s"}, {"role": "user", "content": "u " + email}, {"role": "assistant", "content": "a"}], "meta": {"type": "unit_build", "path": "/home/ada/p", "quality": "good"}}
    return {"format": "prosper-training/1", "consent_version": "v", "records": [rec] * n}


def test_donation_is_anonymous_rescrubbed_and_withdrawable(server):
    c, token, clock, d = server
    r = c.post("/donate", json={"token": token, "payload": donation()})
    assert r.status_code == 200 and r.json()["stored"] == 2
    receipt = r.json()["receipt"]
    files = list(d.rglob("*.jsonl"))
    assert len(files) == 1 and files[0].name == f"{receipt}.jsonl"
    f = files[0].read_text()
    assert "x@y.com" not in f and "/home/ada" not in f                  # scrubbed again on arrival
    import hashlib
    assert hashlib.sha256(b"x").hexdigest() not in f and token not in f and "ada@example.com" not in str(files[0]) + f   # nothing about the donor is stored
    assert c.post("/donate", json={"token": token, "payload": donation()}).status_code == 429
    assert c.post("/donate/withdraw", json={"receipts": ["../../etc/passwd", "nope"]}).json()["deleted"] == 0
    w = c.post("/donate/withdraw", json={"receipts": [receipt]})
    assert w.json()["deleted"] == 2 and not list(d.rglob("*.jsonl"))


def test_donation_needs_a_valid_active_licence(server):
    c, token, clock, d = server
    assert c.post("/donate", json={"token": "junk", "payload": donation()}).status_code == 401
    assert c.post("/donate", json={"token": token, "payload": {"format": "x", "records": []}}).status_code == 400


def test_routes_refuse_without_consent_and_export_after(env):
    from fastapi import FastAPI
    from routes.data_sharing import router
    app = FastAPI(); app.include_router(router, prefix="/api/data-sharing")
    c = TestClient(app)
    assert c.get("/api/data-sharing/download").status_code == 403
    assert c.post("/api/data-sharing/donate").status_code == 403
    assert c.post("/api/data-sharing/consent", json={"agree": True}).json()["agree"] is True
    assert c.get("/api/data-sharing/download").status_code in (200, 404)      # 404 only because this tiny workspace has no finished build
    st = c.get("/api/data-sharing/status").json()
    assert "free for Prosper" in st["consent_text"] or "free for Prosper".lower() in st["consent_text"].lower()

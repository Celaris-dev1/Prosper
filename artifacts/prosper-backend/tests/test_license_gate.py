"""The licence gate in front of a real ASGI app: what a release build without a licence can and cannot reach."""
import time
from pathlib import Path

import jwt
import pytest
from fastapi import FastAPI, WebSocket
from fastapi.responses import PlainTextResponse
from fastapi.testclient import TestClient
from starlette.websockets import WebSocketDisconnect

from core import license_gate as lg


def build(tmp_path, check=lambda: False, bypass=lambda: False):
    ui = tmp_path / "ui"; (ui / "assets").mkdir(parents=True, exist_ok=True); (ui / "index.html").write_text("<html>ui</html>"); (ui / "assets" / "app.js").write_text("x=1")
    (tmp_path / "secret.txt").write_text("outside the ui folder")
    app = FastAPI()

    @app.get("/")
    def root(): return PlainTextResponse("home")

    @app.get("/health")
    def health(): return {"ok": True}

    @app.get("/setup/step")
    def setup(): return {"wizard": True}

    @app.post("/setup/first-build/run")
    def fb(): return {"ran": True}

    @app.get("/activation/status")
    def st(): return {"active": False}

    @app.post("/activate")
    def act(): return {"token": "t"}

    @app.get("/api/builds")
    def builds(): return {"builds": []}

    @app.post("/chat/send")
    def chat(): return {"sent": True}

    @app.get("/builds/{x}")
    def player(x: str): return {"game": x}

    @app.websocket("/ws")
    async def ws(w: WebSocket):
        await w.accept(); await w.send_text("hi"); await w.close()

    app.add_middleware(lg.LicenseGate, ui_dir=str(ui), ttl=60, check=check, bypass=bypass)
    return TestClient(app)


@pytest.fixture(autouse=True)
def fresh_cache():
    lg.invalidate(); lg._CACHE["ok"] = False
    yield
    lg.invalidate()


def test_without_a_licence_only_the_way_to_get_one_is_reachable(tmp_path):
    c = build(tmp_path)
    for path in ("/", "/health", "/setup/step", "/activation/status"):
        assert c.get(path).status_code == 200, path
    for path in ("/assets/app.js", "/index.html"):          # the UI's own files get through (this test app serves none, so the app answers 404, not the gate's 402)
        assert c.get(path).status_code != 402, path
    assert c.post("/activate").status_code == 200 and c.post("/setup/first-build/run").status_code == 200
    for method, path in (("get", "/api/builds"), ("post", "/chat/send"), ("get", "/builds/abc"), ("get", "/docs"), ("get", "/openapi.json"), ("delete", "/anything"), ("get", "/nothing-here")):
        r = getattr(c, method)(path)
        assert r.status_code == 402 and r.json()["error"] == "license_required" and r.json()["setup"] == "/setup", (method, path, r.status_code)


def test_path_tricks_do_not_reach_files_outside_the_ui_folder(tmp_path):
    c = build(tmp_path)
    for path in ("/../secret.txt", "/%2e%2e/secret.txt", "/assets/../../secret.txt", "/assets/%2e%2e/%2e%2e/secret.txt"):
        assert c.get(path).status_code in (402, 404), path


def test_websockets_are_refused_without_a_licence(tmp_path):
    c = build(tmp_path)
    with pytest.raises(WebSocketDisconnect) as e:
        with c.websocket_connect("/ws") as w:
            w.receive_text()
    assert e.value.code == 4402
    lg.invalidate()
    c2 = build(tmp_path, check=lambda: True)
    with c2.websocket_connect("/ws") as w:
        assert w.receive_text() == "hi"


def test_with_a_licence_everything_is_reachable(tmp_path):
    c = build(tmp_path, check=lambda: True)
    assert c.get("/api/builds").status_code == 200 and c.post("/chat/send").status_code == 200 and c.get("/builds/abc").status_code == 200


def test_the_default_is_deny_a_failing_check_counts_as_no_licence(tmp_path):
    def boom(): raise RuntimeError("licence store unreadable")
    assert build(tmp_path, check=boom).get("/api/builds").status_code == 402


def test_a_developer_build_skips_the_gate(tmp_path):
    assert build(tmp_path, bypass=lambda: True).get("/api/builds").status_code == 200


def test_the_verdict_is_cached_until_invalidated(tmp_path):
    state = {"ok": False, "calls": 0}
    def check(): state["calls"] += 1; return state["ok"]
    c = build(tmp_path, check=check)
    assert c.get("/api/builds").status_code == 402 and c.get("/api/builds").status_code == 402 and state["calls"] == 1
    state["ok"] = True
    assert c.get("/api/builds").status_code == 402, "still cached"
    lg.invalidate()
    assert c.get("/api/builds").status_code == 200 and state["calls"] == 2


def test_the_real_check_with_a_real_token_through_the_gate(tmp_path, monkeypatch):
    """No stubs in the licence logic: a release build, a real key, a real token, activation and revocation."""
    from cryptography.hazmat.primitives import serialization
    from cryptography.hazmat.primitives.asymmetric import rsa
    from core import license_verifier as v, release
    k = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    priv = k.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption())
    (tmp_path / "pub.pem").write_bytes(k.public_key().public_bytes(serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo))
    (tmp_path / "RELEASE").write_text("x")
    monkeypatch.setattr(release, "RELEASE_MARKER", tmp_path / "RELEASE"); monkeypatch.setattr(v, "KEY_FILE", tmp_path / "pub.pem"); monkeypatch.setattr(v, "get_license_dir", lambda: str(tmp_path / "lic"))
    monkeypatch.setattr(v, "_current_machine_id", lambda: "m")
    for var in ("PROSPER_DEV_MODE", "PROSPER_SKIP_LICENSE", "DEBUG"):
        monkeypatch.setenv(var, "1")                                  # all three bypass variables set, as on a messy customer machine
    c = build(tmp_path, check=lg._default_check, bypass=release.license_bypass_active)
    assert c.get("/api/builds").status_code == 402, "a release build ignores the bypass variables"
    v.save_license(jwt.encode({"customer": "Ada", "tier": "pro", "seats": 1, "machine_id": "m", "exp": int(time.time()) + 3600}, priv, algorithm="RS256"))
    lg.invalidate(); assert c.get("/api/builds").status_code == 200 and lg._CACHE["tier"] == "pro"
    v._save_state({"revoked_since": time.time() - 40 * 86400}); lg.invalidate()
    assert c.get("/api/builds").status_code == 402, "a revoked licence locks the API after the grace period"

"""The activation route against a real local 'activation server': what a good licence, a forged one and a mismatched one do."""
import json
import threading
import time
from http.server import BaseHTTPRequestHandler, HTTPServer

import jwt
import pytest
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi import FastAPI
from fastapi.testclient import TestClient


def keypair():
    k = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    return (k.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption()),
            k.public_key().public_bytes(serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo))


OWNER_PRIV, OWNER_PUB = keypair()
OTHER_PRIV, _ = keypair()


class Server:
    """A throwaway activation server: replies with whatever the test set, and remembers what it was sent."""
    def __init__(self):
        self.reply = (200, {}); self.got = []
        outer = self

        class H(BaseHTTPRequestHandler):
            def do_POST(self):
                n = int(self.headers.get("content-length", 0)); outer.got.append(json.loads(self.rfile.read(n) or b"{}"))
                code, body = outer.reply; raw = json.dumps(body).encode()
                self.send_response(code); self.send_header("content-type", "application/json"); self.send_header("content-length", str(len(raw))); self.end_headers(); self.wfile.write(raw)

            def log_message(self, *a): pass
        self.httpd = HTTPServer(("127.0.0.1", 0), H); self.url = f"http://127.0.0.1:{self.httpd.server_address[1]}"
        threading.Thread(target=self.httpd.serve_forever, daemon=True).start()


@pytest.fixture
def env(monkeypatch, tmp_path):
    from core import license_verifier as v, release, license_gate as lg
    from routes import activation as act
    for var in ("PROSPER_DEV_MODE", "PROSPER_RELEASE", "PROSPER_SKIP_LICENSE", "DEBUG", "PROSPER_LICENSE_HS256_SECRET", "PROSPER_LICENSE_PUBLIC_KEY"):
        monkeypatch.delenv(var, raising=False)
    (tmp_path / "RELEASE").write_text("x"); (tmp_path / "pub.pem").write_bytes(OWNER_PUB)
    monkeypatch.setattr(release, "RELEASE_MARKER", tmp_path / "RELEASE"); monkeypatch.setattr(v, "KEY_FILE", tmp_path / "pub.pem")
    monkeypatch.setattr(v, "get_license_dir", lambda: str(tmp_path / "lic")); monkeypatch.setattr(v, "_current_machine_id", lambda: "this-machine")
    monkeypatch.setattr(act, "LICENSE_PATH", tmp_path / "license.json")
    srv = Server(); monkeypatch.setattr(act, "ACTIVATION_SERVER_URL", srv.url)
    app = FastAPI(); app.include_router(act.router, prefix="/activation")
    lg.invalidate()
    yield TestClient(app), srv, v
    srv.httpd.shutdown(); lg.invalidate()


def tok(priv=OWNER_PRIV, **kw):
    c = {"customer": "Ada", "tier": "pro", "seats": 1, "machine_id": "this-machine", "exp": int(time.time()) + 3600, **kw}
    return jwt.encode(c, priv, algorithm="RS256")


def test_a_good_licence_activates_and_reports_what_the_verified_token_says(env):
    c, srv, v = env
    srv.reply = (200, {"token": tok(tier="studio"), "tier": "free", "customer": "x"})          # the server's JSON lies about the tier: the token wins
    r = c.post("/activation/activate", json={"pin": "abc-123"})
    assert r.status_code == 200 and r.json()["tier"] == "studio", r.text
    assert v.check_license().tier == "studio" and v.current_tier() == "studio"
    assert srv.got[0]["pin"] == "ABC-123" and srv.got[0]["machine_id"] == "this-machine", "the activation request must carry this machine's real fingerprint"


def test_a_licence_signed_with_the_wrong_key_is_not_kept(env):
    c, srv, v = env
    srv.reply = (200, {"token": tok(priv=OTHER_PRIV)})
    r = c.post("/activation/activate", json={"pin": "p"})
    assert r.status_code == 400 and "cannot use" in r.json()["detail"]
    assert v.current_tier() == "free" and v._load_token() is None


def test_a_licence_bound_to_another_machine_is_not_kept(env):
    c, srv, v = env
    srv.reply = (200, {"token": tok(machine_id="somebody-elses")})
    assert c.post("/activation/activate", json={"pin": "p"}).status_code == 400 and v._load_token() is None


def test_server_problems_are_reported_cleanly(env, monkeypatch):
    from routes import activation as act
    c, srv, v = env
    srv.reply = (404, {}); assert c.post("/activation/activate", json={"pin": "p"}).status_code == 404
    srv.reply = (403, {"detail": "pin already used"}); r = c.post("/activation/activate", json={"pin": "p"}); assert r.status_code == 403 and "already used" in r.json()["detail"]
    srv.reply = (200, {}); assert c.post("/activation/activate", json={"pin": "p"}).status_code == 500
    assert c.post("/activation/activate", json={"pin": "  "}).status_code == 400
    monkeypatch.setattr(act, "ACTIVATION_SERVER_URL", "http://127.0.0.1:9"); assert c.post("/activation/activate", json={"pin": "p"}).status_code == 503
    assert v._load_token() is None


def test_deactivate_really_removes_the_licence(env):
    c, srv, v = env
    srv.reply = (200, {"token": tok()}); assert c.post("/activation/activate", json={"pin": "p"}).status_code == 200 and v.current_tier() == "pro"
    assert c.delete("/activation/deactivate").json()["deactivated"] is True
    assert v.current_tier() == "free" and v._load_token() is None
    assert c.delete("/activation/deactivate").json()["deactivated"] is False
    st = c.get("/activation/status").json(); assert st["active"] is False

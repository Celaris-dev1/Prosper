"""The Google Apps Script licensing backend (deploy/google-apps-script/*.gs): its own Node tests, and a real Prosper install activating against it
through the same 302-redirect, status-in-the-body protocol the Web App uses."""
import shutil
import subprocess
import time
from pathlib import Path

import httpx
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

GAS = Path(__file__).resolve().parents[3] / "deploy" / "google-apps-script"
node = shutil.which("node")
pytestmark = pytest.mark.skipif(not node, reason="node not installed")
ADMIN = {"secret": "adminsecret"}


def test_every_script_file_is_small_enough_to_paste_on_a_phone():
    sizes = {f.name: f.stat().st_size for f in GAS.glob("*.gs")}
    assert sizes and max(sizes.values()) <= 10_000, sizes          # a phone editor froze on one 44 KB file; keep every file small
    assert not (GAS / "Code.gs").exists()


def test_manifest_declares_a_scope_for_every_google_service_the_code_uses():
    import json
    scopes = json.loads((GAS / "appsscript.json").read_text())["oauthScopes"]
    code = "".join(f.read_text() for f in GAS.glob("*.gs"))
    need = {"UrlFetchApp": "script.external_request", "GmailApp": "gmail.readonly", "MailApp": "script.send_mail", "SpreadsheetApp": "spreadsheets", "ScriptApp.newTrigger": "script.scriptapp"}
    for api, scope in need.items():
        if api in code:
            assert any(x.endswith("/" + scope) for x in scopes), f"{api} is used but {scope} is not in appsscript.json (the editor refuses the call)"


def test_bootstrap_is_pinned_to_a_full_commit_and_stays_tiny():
    import re
    b = (GAS / "bootstrap" / "Bootstrap.gs").read_text()
    assert re.search(r"/[0-9a-f]{40}/prosper-licensing/", b) and len(b) < 3000


def test_code_gs_unit_tests_pass():
    r = subprocess.run([node, "--test", "test/code.test.cjs"], cwd=GAS, capture_output=True, text=True, timeout=120)
    assert r.returncode == 0, r.stdout[-3000:] + r.stderr[-1000:]


@pytest.fixture
def gas(monkeypatch, tmp_path):
    from core import license_verifier as v, release, license_gate as lg
    from routes import activation as act
    for var in ("PROSPER_DEV_MODE", "PROSPER_RELEASE", "PROSPER_SKIP_LICENSE", "DEBUG", "PROSPER_LICENSE_HS256_SECRET", "PROSPER_LICENSE_PUBLIC_KEY"):
        monkeypatch.delenv(var, raising=False)
    proc = subprocess.Popen([node, "test/serve.cjs"], cwd=GAS, stdout=subprocess.PIPE, text=True)
    try:
        port = int(proc.stdout.readline())
        base = f"http://127.0.0.1:{port}/macros/s/TESTID/exec"
        (tmp_path / "RELEASE").write_text("x"); (tmp_path / "pub.pem").write_text(httpx.get(f"http://127.0.0.1:{port}/pubkey").text)
        monkeypatch.setattr(release, "RELEASE_MARKER", tmp_path / "RELEASE"); monkeypatch.setattr(v, "KEY_FILE", tmp_path / "pub.pem")
        monkeypatch.setattr(v, "get_license_dir", lambda: str(tmp_path / "lic")); monkeypatch.setattr(v, "_current_machine_id", lambda: "this-machine")
        monkeypatch.setattr(act, "LICENSE_PATH", tmp_path / "license.json"); monkeypatch.setattr(act, "ACTIVATION_SERVER_URL", base)
        monkeypatch.setattr(v, "_ACTIVATION_SERVER_URL", base)
        app = FastAPI(); app.include_router(act.router, prefix="/activation"); lg.invalidate()

        def call(action, **body):
            r = httpx.post(f"{base}?action={action}", json=body, follow_redirects=True, timeout=20)
            return r.status_code, r.json()
        yield TestClient(app), call, v
        lg.invalidate()
    finally:
        proc.kill()


def paid_pin(call, tier="solo"):
    _, o = call("bank_order", tier=tier, email="ada@example.com")
    assert call("admin_confirm", id=o["id"], **ADMIN)[1]["status"] == "paid"
    return [x for x in call("admin_orders", **ADMIN)[1]["orders"] if x["id"] == o["id"]][0]["pin"]


def test_install_activates_against_the_web_app_and_the_licence_verifies_offline(gas):
    client, call, v = gas
    pin = paid_pin(call, "team")
    r = client.post("/activation/activate", json={"pin": pin})
    assert r.status_code == 200 and r.json()["tier"] == "pro", r.text                  # RS256 token signed by Code.gs passes the real verifier
    info = v.check_license()
    assert info.tier == "pro" and info.seats == 5 and info.machine_id == "this-machine"


def test_web_app_status_codes_reach_the_route(gas):
    client, call, v = gas
    assert client.post("/activation/activate", json={"pin": "NOPE-NOPE-NOPE"}).status_code == 404
    pin = paid_pin(call)
    assert client.post("/activation/activate", json={"pin": pin}).status_code == 200
    call("admin_revoke", pin=pin, **ADMIN)
    assert client.post("/activation/activate", json={"pin": pin}).status_code == 403


def test_online_recheck_sees_revocation(gas):
    import asyncio
    client, call, v = gas
    pin = paid_pin(call)
    assert client.post("/activation/activate", json={"pin": pin}).status_code == 200
    token = v._load_token()
    assert asyncio.run(v._online_verify(token))["valid"] is True
    call("admin_revoke", pin=pin, **ADMIN)
    out = asyncio.run(v._online_verify(token))
    assert out["valid"] is False and out["revoked"] is True


def test_python_servers_are_still_called_the_old_way():
    from core import activation_client as ac
    assert not ac.is_apps_script("https://activation.prolu.dev") and not ac.is_apps_script("http://127.0.0.1:8100")
    assert ac.is_apps_script("https://script.google.com/macros/s/AKfy/exec")

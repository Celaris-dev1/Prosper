"""`prosper activate --pin X` posts the PIN to the local Prosper and reports the result."""
import importlib.util
import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

import pytest


@pytest.fixture
def launcher():
    spec = importlib.util.spec_from_file_location("launcher_a", Path(__file__).resolve().parents[1] / "scripts" / "prosper_launcher.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _serve(status, body):
    seen = {}

    class H(BaseHTTPRequestHandler):
        def do_POST(self):
            seen["path"] = self.path
            seen["body"] = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps(body).encode())

        def log_message(self, *a):
            pass

    srv = HTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, seen


def test_activate_posts_the_pin(launcher, monkeypatch, capsys):
    srv, seen = _serve(200, {"activated": True, "tier": "solo"})
    monkeypatch.setattr(launcher, "running", lambda: {"port": srv.server_port})
    assert launcher.activate_cli(["--pin", "WH92-6XX2-X4XT"]) == 0
    assert seen["path"] == "/activation/activate" and seen["body"] == {"pin": "WH92-6XX2-X4XT"}
    assert "Activated" in capsys.readouterr().out
    srv.shutdown()


def test_activate_reports_a_refusal(launcher, monkeypatch, capsys):
    srv, _ = _serve(404, {"detail": "PIN not found. Check your PIN and try again."})
    monkeypatch.setattr(launcher, "running", lambda: {"port": srv.server_port})
    assert launcher.activate_cli(["--pin=NOPE"]) == 1
    assert "PIN not found" in capsys.readouterr().err
    srv.shutdown()


def test_activate_needs_a_pin(launcher, capsys):
    assert launcher.activate_cli([]) == 2

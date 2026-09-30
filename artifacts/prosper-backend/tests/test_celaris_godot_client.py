"""The generated Godot clients (scaffolds/celaris/clients/godot) against a live backend, in headless Godot."""
import os
import shutil
import socket
import subprocess
import time
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent / "scaffolds" / "celaris"
GODOT = next((p for p in Path("/home/user/tools/godot").glob("Godot*linux*")), None) if Path("/home/user/tools/godot").is_dir() else None
GODOT = os.environ.get("GODOT_BIN") or shutil.which("godot") or (str(GODOT) if GODOT else None)


def _port():
    s = socket.socket(); s.bind(("127.0.0.1", 0)); p = s.getsockname()[1]; s.close(); return p


@pytest.mark.skipif(not GODOT or not shutil.which("node") or not (ROOT / "backend" / "node_modules").is_dir(),
                    reason="needs godot, node and the backend's installed dependencies")
def test_generated_godot_client_plays_a_session(tmp_path):
    proj = tmp_path / "proj"
    shutil.copytree(ROOT / "test_godot", proj)
    for f in ("api.gd", "realtime.gd"):
        shutil.copy(ROOT / "clients" / "godot" / f, proj / f)
    port = _port()
    env = dict(os.environ, PORT=str(port), JWT_SECRET="t")
    srv = subprocess.Popen(["node", "src/server.js"], cwd=ROOT / "backend", env=env,
                           stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    try:
        for _ in range(50):
            try:
                socket.create_connection(("127.0.0.1", port), 0.2).close(); break
            except OSError:
                time.sleep(0.1)
        subprocess.run([GODOT, "--headless", "--path", str(proj), "--import"], capture_output=True, timeout=120)
        res = subprocess.run([GODOT, "--headless", "--path", str(proj)], capture_output=True, text=True, timeout=120,
                             env=dict(os.environ, BACKEND_PORT=str(port)))
        out = res.stdout + res.stderr
        assert "GD_CLIENT PASS" in out, out[-1500:]
    finally:
        srv.terminate()

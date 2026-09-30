"""Two-client multiplayer gate: serve a 3D web game from the Celaris backend, open it twice, and judge
the state the game publishes (window.__prosper.net). Verdicts:

  mp-no-connect  a client never connected to the backend
  mp-no-peer     both connected but one never saw the other in the room
  mp-no-move     client A's input did not move A on the server
  mp-desync      B's view of A did not follow A, or ended up far from A's own view
  mp-ok          both saw each other, A moved, and B followed A

    python -m conductor.mp_play <dir with index.html> [--keep shots_dir]
"""
from __future__ import annotations

import argparse
import json
import os
import socket
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import Any, Dict, Optional

BACKEND = Path(__file__).resolve().parent.parent
PROBE_MP = BACKEND / "scripts" / "verify-mp.cjs"
SERVER_DIR = BACKEND / "scaffolds" / "celaris" / "backend"
MAX_GAP = 3.0      # B's view of A may lag A's own view by this many world units


def judge_mp(probe: Dict[str, Any]) -> Dict[str, Any]:
    """Pure: turn the probe's measurements into a verdict."""
    if probe.get("fatal"):
        return {"verdict": "not-run", "detail": f"browser probe failed: {probe['fatal']}"}
    a, b = probe.get("a") or {}, probe.get("b") or {}
    if not (a.get("connected") and b.get("connected")):
        who = "A" if not a.get("connected") else "B"
        errs = "; ".join((probe.get("errors") or [])[:3])
        return {"verdict": "mp-no-connect",
                "detail": f"client {who} never connected to the backend (is ?online=1 handled and the session published "
                          f"to window.__prosperNet?) {errs}".strip()}
    if not (a.get("seesPeer") and b.get("seesPeer")):
        return {"verdict": "mp-no-peer",
                "detail": "both clients connected but each did not see the other in the room "
                          f"(A sees B: {bool(a.get('seesPeer'))}, B sees A: {bool(b.get('seesPeer'))}); the room join or "
                          "the remote player list is not wired"}
    if not a.get("moved"):
        return {"verdict": "mp-no-move",
                "detail": "holding W moved client A by less than 1.5 units on the server: the game does not send its "
                          "move direction with the input message"}
    gap = probe.get("gap")
    if not b.get("followed") or (gap is not None and gap > MAX_GAP):
        return {"verdict": "mp-desync",
                "detail": f"A moved {probe.get('travel')} units but B's view of A {'never moved' if not b.get('followed') else 'ended ' + str(gap) + ' units away'}"}
    return {"verdict": "mp-ok", "detail": f"A moved {probe.get('travel')} units; B followed (gap {gap})"}


def _free_port() -> int:
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    p = s.getsockname()[1]
    s.close()
    return p


def check(root: Path, keep: Optional[Path] = None) -> Dict[str, Any]:
    from conductor import godot_play as _gp
    root = Path(root)
    if not (root / "index.html").is_file():
        return {"verdict": "no-canvas", "detail": f"{root} has no index.html"}
    if not (SERVER_DIR / "node_modules").is_dir():
        return {"verdict": "not-run", "detail": f"backend dependencies missing: run npm install in {SERVER_DIR}"}
    work = Path(tempfile.mkdtemp(prefix="mp_play_"))
    shots = Path(keep) if keep else work / "shots"
    shots.mkdir(parents=True, exist_ok=True)
    port = _free_port()
    env = dict(os.environ, PORT=str(port), JWT_SECRET=os.urandom(16).hex(), STATIC_DIR=str(root.resolve()),
               DB_PATH=":memory:")
    srv = subprocess.Popen(["node", "src/server.js"], cwd=SERVER_DIR, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        for _ in range(60):
            try:
                socket.create_connection(("127.0.0.1", port), 0.2).close()
                break
            except OSError:
                time.sleep(0.1)
        res = subprocess.run(["node", str(PROBE_MP), f"http://127.0.0.1:{port}", str(shots)], capture_output=True,
                             text=True, timeout=420, env=_gp._node_env())
    except subprocess.TimeoutExpired:
        return {"verdict": "not-run", "detail": "multiplayer probe timed out", "shots": str(shots)}
    finally:
        srv.terminate()
    last = (res.stdout or "").strip().splitlines()[-1:] or ["{}"]
    try:
        probe = json.loads(last[0])
    except ValueError:
        return {"verdict": "not-run", "detail": "probe printed no result: " + (res.stderr or "")[-300:], "shots": str(shots)}
    out = judge_mp(probe)
    out.update({"probe": {k: probe.get(k) for k in ("a", "b", "gap", "travel")}, "console_errors": probe.get("errors"),
                "shots": str(shots)})
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description="Two-client multiplayer check for a 3D web game.")
    ap.add_argument("root")
    ap.add_argument("--keep")
    a = ap.parse_args()
    v = check(Path(a.root).resolve(), Path(a.keep) if a.keep else None)
    print(f"MP_PLAY_VERDICT: {v['verdict']}")
    print(v.get("detail", ""))
    print("probe:", json.dumps(v.get("probe")))
    if v.get("shots"):
        print("screenshots:", v["shots"])
    return 0 if v["verdict"] == "mp-ok" else 1


if __name__ == "__main__":
    sys.exit(main())

"""Capture evidence frames from a built browser game (scripts/capture-frames.cjs over a local static server)."""
from __future__ import annotations

import json
import os
import socket
import subprocess
import sys
import time
import urllib.request
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

SCRIPT = Path(__file__).resolve().parents[2] / "scripts" / "capture-frames.cjs"
# Same tiny server the play gate uses, so a tree is served exactly as it is judged.
_SERVER = ("import http.server,socketserver,sys,os;os.chdir(sys.argv[1]);"
           "h=http.server.SimpleHTTPRequestHandler;h.log_message=lambda *a,**k:None;"
           "socketserver.TCPServer.allow_reuse_address=True;"
           "socketserver.ThreadingTCPServer(('127.0.0.1',int(sys.argv[2])),h).serve_forever()")


def _hold(keys, ms):
    return {"type": "hold", "keys": keys, "ms": ms}


_SIDE = [_hold(["d", "ArrowRight"], 1200), {"type": "tap", "keys": ["Space"]}, _hold(["a", "ArrowLeft"], 600),
         _hold(["w", "ArrowUp"], 300)]
_TOPDOWN = [_hold(["w", "ArrowUp"], 1000), _hold(["d", "ArrowRight"], 800), _hold(["s", "ArrowDown"], 800),
            _hold(["a", "ArrowLeft"], 600), {"type": "tap", "keys": ["Space"]}]
_RACING = [_hold(["w", "ArrowUp"], 1600), _hold(["a", "ArrowLeft"], 600), _hold(["w", "ArrowUp"], 800)]
_POINTER = [{"type": "click", "x": 0.5, "y": 0.5}, {"type": "wait", "ms": 300}, {"type": "click", "x": 0.35, "y": 0.5},
            {"type": "click", "x": 0.65, "y": 0.5}, {"type": "wait", "ms": 300},
            {"type": "drag", "fromX": 0.4, "fromY": 0.6, "x": 0.6, "y": 0.4}, {"type": "click", "x": 0.5, "y": 0.7}]
_DEFENSE = [{"type": "click", "x": 0.3, "y": 0.5}, {"type": "click", "x": 0.5, "y": 0.4}, {"type": "wait", "ms": 400},
            {"type": "click", "x": 0.7, "y": 0.6}, {"type": "tap", "keys": ["Space"]}]

# The same inputs for every build of a kind, so two builds are compared on equal footing
# (the idea behind Genex's per-kind play scripts). Keyed by the swarm's `_family`.
FAMILY_SCRIPTS = {
    "side_view": _SIDE, "top_down_action": _TOPDOWN, "top_down_adventure": _TOPDOWN, "racing": _RACING,
    "grid_puzzle": _POINTER, "turn_based": _POINTER, "management": _POINTER, "narrative_ui": _POINTER,
    "physics_toy": _POINTER, "wave_defense": _DEFENSE,
}


def script_for(family: str) -> Optional[list]:
    """The play script for a game family, or None for the generic burst of common controls."""
    return FAMILY_SCRIPTS.get((family or "").strip().lower())


@dataclass
class Evidence:
    """What one look at a build produced. `frames` empty means nothing could be measured."""
    frames: list = field(default_factory=list)        # [{name, path}]
    console_errors: list = field(default_factory=list)
    page_errors: list = field(default_factory=list)
    states: list = field(default_factory=list)
    scene_keys: list = field(default_factory=list)
    error: Optional[str] = None

    @property
    def measured(self) -> bool:
        return bool(self.frames)

    def paths(self) -> list:
        return [f["path"] for f in self.frames]

    def summary(self) -> str:
        """Text the judges see beside the pictures. State is self-reported and can be wrong."""
        lines = [f"console errors: {len(self.console_errors)}", f"page errors: {len(self.page_errors)}"]
        lines += [f"  - {e[:160]}" for e in (self.page_errors + self.console_errors)[:5]]
        for i, s in enumerate(self.states):
            lines.append(f"state {i}: active scenes {s.get('active_scenes')}, visible text {str(s.get('text', ''))[:80]!r}")
        return "\n".join(lines)


def _free_port() -> int:
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    port = s.getsockname()[1]
    s.close()
    return port


def capture(units_dir: Path, out_dir: Path, boot_ms: int = 3000, timeout: int = 150, family: str = "") -> Evidence:
    """Serve `units_dir`, drive the game like a player and photograph it. Never raises."""
    ev = Evidence()
    units_dir = Path(units_dir).resolve()
    if not (units_dir / "index.html").is_file():
        ev.error = "no index.html"
        return ev
    port = _free_port()
    srv = subprocess.Popen([sys.executable, "-c", _SERVER, str(units_dir), str(port)],
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        for _ in range(30):
            try:
                urllib.request.urlopen(f"http://127.0.0.1:{port}/index.html", timeout=1)
                break
            except Exception:
                time.sleep(0.2)
        env = os.environ.copy()
        env.update(BASE=f"http://127.0.0.1:{port}", OUT=str(out_dir), BOOT_MS=str(boot_ms))
        sc = script_for(family)
        if sc:
            env["CAPTURE_SCRIPT"] = json.dumps(sc)
        try:
            root = subprocess.run(["npm", "root", "-g"], capture_output=True, text=True, timeout=10).stdout.strip()
            if root:
                env["NODE_PATH"] = root + os.pathsep + env.get("NODE_PATH", "")
        except Exception:
            pass
        r = subprocess.run(["node", str(SCRIPT)], capture_output=True, text=True, timeout=timeout, env=env)
        line = (r.stdout or "").strip().splitlines()[-1] if (r.stdout or "").strip() else ""
        data = json.loads(line) if line else {}
        ev.frames = [f for f in data.get("frames", []) if Path(f.get("path", "")).is_file()]
        ev.console_errors = data.get("console_errors", [])
        ev.page_errors = data.get("page_errors", [])
        ev.states = data.get("states", [])
        ev.scene_keys = data.get("scene_keys", [])
        ev.error = data.get("error") or (None if ev.frames else (r.stderr or "no frames")[-200:])
    except Exception as e:  # capture must never break a build
        ev.error = f"{type(e).__name__}: {e}"[:200]
    finally:
        srv.kill()
    return ev

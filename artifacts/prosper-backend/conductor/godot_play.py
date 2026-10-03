"""Godot play gate: export a Godot project to the web, load it in headless Chromium,
and judge whether it actually shows and does anything.

The headless *parse* probe in the service only counts ``SCRIPT ERROR`` lines, so a game
that boots into an empty scene passes it (Lantern Hopper: completeness 1.0, verified,
and a flat dark screen). This gate looks at what a player would see.

    venv/bin/python -m conductor.godot_play <units_dir> [--keep DIR]

Verdicts (same vocabulary as the Phaser gate where it applies):
  playable      pixels drawn, no engine errors, the picture changes with time or input
  blank-render  the canvas never holds more than a couple of colours
  game-error    the engine or a script logged errors while running
  no-start      the game never left its first screen (Play never worked)
  no-response   the game started but nothing changes under input
  export-failed the project could not be exported to the web
  no-canvas     the exported page never created a canvas
  not-run       Godot, its export templates or Playwright are missing
"""
from __future__ import annotations

import argparse
import functools
import http.server
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
from pathlib import Path
from typing import Any, Dict, List, Optional

BACKEND = Path(__file__).resolve().parent.parent
PROBE = BACKEND / "scripts" / "verify-godot-play.cjs"
PROBE_3D = BACKEND / "scripts" / "verify-3d.cjs"

# Colours below this in EVERY frame means nothing but the clear colour is on screen.
BLANK_MAX_COLORS = 2
# Mean luminance change (0-255) between two frames that counts as "the picture moved".
MOTION_MIN_DIFF = 0.3

_PRESET = """[preset.0]

name="Web"
platform="Web"
runnable=true
advanced_options=false
dedicated_server=false
custom_features=""
export_filter="all_resources"
include_filter=""
exclude_filter="repair/*, tests/*, **/*.md"
export_path="out/index.html"
encryption_include_filters=""
encryption_exclude_filters=""
seed=0
encrypt_pck=false
encrypt_directory=false

[preset.0.options]

custom_template/debug=""
custom_template/release=""
variant/extensions_support=false
variant/thread_support=false
vram_texture_compression/for_desktop=true
vram_texture_compression/for_mobile=false
html/export_icon=true
html/custom_html_shell=""
html/head_include=""
html/canvas_resize_policy=2
html/focus_canvas_on_start=true
html/experimental_virtual_keyboard=false
progressive_web_app/enabled=false
"""


def godot_bin() -> Optional[str]:
    for cand in (os.environ.get("GODOT_BIN"), shutil.which("godot4"), shutil.which("godot")):
        if cand and Path(cand).exists():
            return cand
    for p in sorted((Path.home() / "tools" / "godot").glob("Godot_v*_linux.x86_64")):
        return str(p)
    return None


def _data_home() -> Optional[Path]:
    """The XDG data dir that holds godot/export_templates/<version>/. Godot resolves it from HOME,
    and the server's effective home differs from the one scripts/install_godot.sh ran under
    (the first web export in a build failed with 'No export template found' under /home/prosper),
    so find the templates wherever they are and hand Godot that location explicitly."""
    cands = [os.environ.get("GODOT_DATA_HOME"), "/home/user/tools/godot-data",
             str(Path.home() / ".local" / "share"), "/root/.local/share"]
    for c in cands:
        if c and any(Path(c).glob("godot/export_templates/*/web_nothreads_release.zip")):
            return Path(c)
    return None


def _templates_present() -> bool:
    return _data_home() is not None


def _godot_env() -> Dict[str, str]:
    env = dict(os.environ)
    home = _data_home()
    if home:
        env["XDG_DATA_HOME"] = str(home)
    return env


def _run(cmd: List[str], cwd: Path, timeout: int) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, cwd=str(cwd), capture_output=True, text=True, timeout=timeout,
                          env=_godot_env())


def export_web(project: Path, out_dir: Path) -> Dict[str, Any]:
    """Export ``project`` (a copy is made) to ``out_dir``/index.html. Never raises."""
    binary = godot_bin()
    if not binary:
        return {"ok": False, "detail": "Godot binary not found (scripts/install_godot.sh installs it)"}
    if not _templates_present():
        return {"ok": False, "detail": "Godot web export templates not installed (scripts/install_godot.sh)"}
    work = Path(tempfile.mkdtemp(prefix="godot_play_"))
    try:
        proj = work / "proj"
        shutil.copytree(project, proj, ignore=shutil.ignore_patterns(
            "node_modules", ".git", "repair", "__pycache__", ".godot", "debug"))
        if not (proj / "project.godot").is_file():
            return {"ok": False, "detail": "no project.godot at the project root"}
        (proj / "export_presets.cfg").write_text(_PRESET, encoding="utf-8")
        out_dir.mkdir(parents=True, exist_ok=True)
        try:
            _run([binary, "--headless", "--path", str(proj), "--import"], proj, 180)
            res = _run([binary, "--headless", "--path", str(proj), "--export-release", "Web",
                        str(out_dir / "index.html")], proj, 300)
        except subprocess.TimeoutExpired as e:
            return {"ok": False, "detail": f"godot export timed out after {e.timeout}s"}
        if not (out_dir / "index.html").is_file():
            tail = "\n".join(((res.stdout or "") + (res.stderr or "")).strip().splitlines()[-12:])
            return {"ok": False, "detail": "export produced no index.html:\n" + tail}
        return {"ok": True, "detail": ""}
    finally:
        shutil.rmtree(work, ignore_errors=True)


class _Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *_a, **_k):  # noqa: D401 - silence per-request logging
        pass


def _serve(directory: Path):
    handler = functools.partial(_Quiet, directory=str(directory))
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv


def _node_env() -> Dict[str, str]:
    env = dict(os.environ)
    try:
        root = subprocess.run(["npm", "root", "-g"], capture_output=True, text=True, timeout=15).stdout.strip()
    except Exception:
        root = ""
    if root:
        env["NODE_PATH"] = root + (os.pathsep + env["NODE_PATH"] if env.get("NODE_PATH") else "")
    return env


def judge(probe: Dict[str, Any]) -> Dict[str, Any]:
    """Turn the browser probe's measurements into a verdict. Pure, so it is unit-tested."""
    if probe.get("fatal"):
        return {"verdict": "not-run", "detail": f"browser probe failed: {probe['fatal']}"}
    if not probe.get("canvas"):
        return {"verdict": "no-canvas", "detail": "the exported page never created a canvas"}
    frames = probe.get("frames") or []
    most = max((f.get("colors", 0) for f in frames), default=0)
    if most <= BLANK_MAX_COLORS:
        return {"verdict": "blank-render",
                "detail": f"the canvas never held more than {most} colour(s) in {len(frames)} frames "
                          "(menu, level and player all invisible)"}
    errors = probe.get("errors") or []
    if errors:
        return {"verdict": "game-error", "detail": "\n".join(errors[:12])}
    if "started" in probe and not probe.get("started") and not probe.get("live"):
        tried = ", ".join(f"{a['name']}={a['diff']}" for a in probe.get("tried") or [])
        return {"verdict": "no-start",
                "detail": "the game never left its first screen: Tab+Enter, Enter, Space and clicks down the "
                          f"middle of the screen changed nothing (change vs the first frame: {tried}). "
                          "The menu's Play button must start the game and the first screen must be reachable "
                          "by Enter/Space or a click."}
    moved = max(probe.get("diffs") or [0])
    if moved < MOTION_MIN_DIFF:
        return {"verdict": "no-response",
                "detail": f"something is drawn ({most} colours) but the picture never changed, "
                          f"idle or under input (largest frame change {moved})"}
    return {"verdict": "playable",
            "detail": f"{most} colours on screen, no errors, picture changes (largest frame change {moved})"}


# Render budget for the game's own pass (software GL says nothing about fps, but draw calls and triangles are the same everywhere).
BUDGET_CALLS = int(os.getenv("PROSPER_BUDGET_CALLS", "400"))
BUDGET_TRIANGLES = int(os.getenv("PROSPER_BUDGET_TRIANGLES", "400000"))


def judge_budget(probe: Dict[str, Any]) -> str:
    """'' when the peak draw calls and triangles of the game's pass are inside the budget (or were not reported)."""
    r = probe.get("render") or {}
    out = []
    if (r.get("peakCalls") or 0) > BUDGET_CALLS:
        out.append(f"draw calls peaked at {r['peakCalls']} (budget {BUDGET_CALLS}): merge or instance repeated meshes")
    if (r.get("peakTriangles") or 0) > BUDGET_TRIANGLES:
        out.append(f"triangles peaked at {r['peakTriangles']} (budget {BUDGET_TRIANGLES}): use lower-poly models or fewer objects")
    return "; ".join(out)


def judge_addons(probe: Dict[str, Any]) -> str:
    """'' when every add-on the build ships is installed, reports no error and passes its own self-test.

    ``expectAddons`` (set by the caller from the build's addons/index.js) names the add-ons that must be present; an add-on that
    is listed but missing from the report, or whose capability the glue never provided, is a broken build even if the game plays."""
    ad = probe.get("addons") or {}
    problems = []
    if ad.get("error"):
        problems.append("could not read add-on state: " + str(ad["error"])[:120])
    report = ad.get("report") or {}
    for aid in probe.get("expectAddons") or []:
        r = report.get(aid)
        if r is None:
            problems.append(f"add-on '{aid}' is shipped but never reported (not installed)")
        elif not r.get("installed"):
            problems.append(f"add-on '{aid}' did not install: {r.get('error') or 'unknown reason'}")
    for aid, r in report.items():
        if r.get("error") and not (aid in (probe.get("expectAddons") or []) and not r.get("installed")):
            problems.append(f"add-on '{aid}' reported an error: {str(r['error'])[:120]}")
    for t in ad.get("tests") or []:
        if not t.get("ok"):
            problems.append(f"add-on '{t.get('id')}' failed its self-test: {str(t.get('detail') or t.get('error') or '')[:120]}")
    return "; ".join(problems)


def judge3d(probe: Dict[str, Any]) -> Dict[str, Any]:
    """Verdict for the state-based 3D probe. Pure, so it is unit-tested.

    Judged on the game's own reported state (scene, bodies, camera), never on elapsed time or on
    how much the picture changed: software rendering runs 3D at a few frames per second."""
    if probe.get("fatal"):
        return {"verdict": "not-run", "detail": f"browser probe failed: {probe['fatal']}"}
    errors = probe.get("errors") or []
    if not probe.get("hook"):
        if errors:
            return {"verdict": "game-error", "detail": "\n".join(errors[:12])}
        return {"verdict": "no-state",
                "detail": "the game never reported state (no frames after 120s): it did not boot, or "
                          "the ProsperProbe autoload is missing or was removed"}
    frames = probe.get("frames") or []
    most = max((f.get("colors", 0) for f in frames), default=0)
    if most <= BLANK_MAX_COLORS:
        return {"verdict": "blank-render",
                "detail": f"the canvas never held more than {most} colour(s) in {len(frames)} frames "
                          "(nothing visible: check the camera, lights and that the world is under the scene)"}
    bad = judge_addons(probe)
    if bad:
        return {"verdict": "addon-error", "detail": bad}
    if errors:
        return {"verdict": "game-error", "detail": "\n".join(errors[:12])}
    if probe.get("menuStuck"):
        return {"verdict": "no-start",
                "detail": f"the start menu ({str(probe.get('menu0'))[:80]!r}) never went away: Enter, Space and "
                          "clicks left it on screen. Its Play/Deploy button must start the game, hide the menu "
                          "and show the world."}
    if not probe.get("started"):
        return {"verdict": "no-start",
                "detail": "the game never left its first screen: Enter, Space and clicks changed neither the "
                          "scene, the camera nor any body. The menu's Play button must start the game and be "
                          "reachable by Enter/Space or a click."}
    if not probe.get("bodies"):
        return {"verdict": "no-world",
                "detail": "the game started but has no CharacterBody3D, RigidBody3D or VehicleBody3D in the "
                          "scene: there is nothing for the player to control"}
    if not probe.get("responded"):
        return {"verdict": "no-response",
                "detail": "W, D, Space, Up and mouse-look moved no body and not the camera "
                          f"({probe.get('bodies')} bodies in the scene); the player is not wired to input"}
    over = judge_budget(probe)
    if over:
        return {"verdict": "over-budget", "detail": over}
    return {"verdict": "playable",
            "detail": f"{most} colours, no errors, started by {probe.get('startedBy')}, "
                      f"'{probe.get('movedBy')}' moved the player ({probe.get('bodies')} bodies)"}


def check(project: Path, keep: Optional[Path] = None, mode: str = "2d") -> Dict[str, Any]:
    """Export ``project`` to the web, play it in headless Chromium, and judge it."""
    project = Path(project)
    work = Path(tempfile.mkdtemp(prefix="godot_play_out_"))
    shots = Path(keep) if keep else work / "shots"
    shots.mkdir(parents=True, exist_ok=True)
    try:
        exp = export_web(project, work / "out")
        if not exp["ok"]:
            v = "not-run" if ("not found" in exp["detail"] or "not installed" in exp["detail"]) else "export-failed"
            return {"verdict": v, "detail": exp["detail"], "shots": str(shots)}
        srv = _serve(work / "out")
        try:
            base = f"http://127.0.0.1:{srv.server_address[1]}"
            res = subprocess.run(["node", str(PROBE_3D if mode == "3d" else PROBE), base, str(shots)],
                                 capture_output=True, text=True, timeout=420 if mode == "3d" else 240,
                                 env=_node_env())
        except subprocess.TimeoutExpired:
            return {"verdict": "not-run", "detail": "browser probe timed out", "shots": str(shots)}
        finally:
            srv.shutdown()
        last = (res.stdout or "").strip().splitlines()[-1:] or ["{}"]
        try:
            probe = json.loads(last[0])
        except ValueError:
            return {"verdict": "not-run", "detail": "browser probe printed no result: " + (res.stderr or "")[-300:],
                    "shots": str(shots)}
        out = judge3d(probe) if mode == "3d" else judge(probe)
        out.update({"frames": probe.get("frames"), "diffs": probe.get("diffs"),
                    "console_errors": probe.get("errors"), "shots": str(shots)})
        if mode == "3d":
            out["probe"] = {k: probe.get(k) for k in ("scene0", "scene1", "startedBy", "movedBy", "bodies",
                                                        "response", "fps", "gameState", "live")}
        return out
    finally:
        shutil.rmtree(work / "out", ignore_errors=True)
        if not keep:
            shutil.rmtree(work, ignore_errors=True)


def main() -> int:
    ap = argparse.ArgumentParser(description="Play a Godot project in a headless browser.")
    ap.add_argument("project")
    ap.add_argument("--keep", help="directory to keep the screenshots in")
    ap.add_argument("--mode", choices=("2d", "3d"), default="2d")
    a = ap.parse_args()
    v = check(Path(a.project).resolve(), Path(a.keep) if a.keep else None, a.mode)
    print(f"GODOT_PLAY_VERDICT: {v['verdict']}")
    print(v.get("detail", ""))
    if v.get("frames"):
        print("frames:", ", ".join(f"{f['name']}={f['colors']}c" for f in v["frames"]), "| diffs:", v.get("diffs"))
    if v.get("shots"):
        print("screenshots:", v["shots"])
    return 0 if v["verdict"] == "playable" else 1


if __name__ == "__main__":
    sys.exit(main())

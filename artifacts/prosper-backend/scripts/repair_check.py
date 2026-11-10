"""Merge + play-gate a game folder exactly as a Prosper build does.

    venv/bin/python scripts/repair_check.py <units_dir> [--platform phaser+js] [--family side_view]

Used by Jules, the repair agent (conductor/repair_agent.py) to check its working copy:
runs ConductorService._ensure_browser_entrypoint (the real merger/bundler) and
_verify_browser_playable (the real post-merge play gate, family probes and
add-on self-tests included), then prints the verdict and every console error.
Exit 0 only when the verdict is playable.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))


def check_godot(units: Path, mode: str = "2d") -> dict:
    """The Godot gate on an assembled project: headless script parse, then export + play in a browser."""
    import subprocess
    from core.godot_wirer import GODOT_BIN
    from conductor import godot_play
    if not GODOT_BIN:
        return {"verdict": "not-run", "detail": "Godot binary not found", "platform": "godot"}
    try:
        subprocess.run([GODOT_BIN, "--headless", "--path", str(units), "--import"],
                       capture_output=True, text=True, timeout=180)
        log = subprocess.run([GODOT_BIN, "--headless", "--path", str(units), "--quit-after", "120"],
                             capture_output=True, text=True, timeout=90)
    except Exception as e:
        return {"verdict": "not-run", "detail": f"godot probe failed: {e}", "platform": "godot"}
    lines = ((log.stdout or "") + "\n" + (log.stderr or "")).splitlines()
    bad = []
    for i, ln in enumerate(lines):
        if "SCRIPT ERROR" in ln:
            chunk = " ".join(x.strip() for x in lines[i:i + 3])
            if "res://scripts/" in chunk:
                bad.append(chunk[:400])
    if bad:
        return {"verdict": "parse-failed", "platform": "godot", "detail": "\n".join(dict.fromkeys(bad))[:6000],
                "console_errors_detail": list(dict.fromkeys(bad))[:30]}
    r = godot_play.check(units, keep=units.parent / "shots", mode=mode) or {"verdict": "not-run", "detail": ""}
    return {**r, "platform": "godot", "console_errors_detail": r.get("console_errors")}


def check(units: Path, platform: str = "phaser+js", family: str = "", pid: str = "repair", mode: str = "2d") -> dict:
    if "godot" in (platform or "").lower():
        return check_godot(units, mode)
    from conductor.service import ConductorService as C
    # The two methods only need these hooks for browser-native games.
    stub = SimpleNamespace(_backend_bringup=lambda _d: ([], []))
    # Also copy non-callable class attributes the gate reads off `self`
    # (e.g. _WEB3D_VERDICTS); the loop below only copies callables.
    for name in dir(C):
        if name.startswith("_") and not name.startswith("__") and not callable(getattr(C, name)):
            setattr(stub, name, getattr(C, name))
    for name in dir(C):
        if name.startswith("_") and not name.startswith("__") and callable(getattr(C, name)):
            setattr(stub, name, getattr(C, name).__get__(stub))
    for stale in (".merge_failed", "__MERGE_MANIFEST__.json"):
        (units / stale).unlink(missing_ok=True)
    import contextlib
    import io
    log = io.StringIO()
    with contextlib.redirect_stdout(log), contextlib.redirect_stderr(log):
        C._ensure_browser_entrypoint(stub, pid, units, platform)
    mf = units / ".merge_failed"
    if mf.is_file():
        # the merger prints its esbuild errors to stdout; without them the agent gets no evidence
        text = mf.read_text(encoding="utf-8", errors="replace")
        said = "\n".join(l for l in log.getvalue().splitlines() if "error" in l.lower() or "MERGE_FAILED" in l)
        return {"verdict": "merge-failed", "detail": (text + "\n" + said).strip()}
    scenes = units / "scenes.json"
    v = C._verify_browser_playable(stub, pid, units, platform, str(scenes) if scenes.is_file() else None,
                                   family=family) or {"verdict": "not-run", "detail": ""}
    return look_pass(units, v)


def look_pass(units: Path, v: dict) -> dict:
    """In a look pass (LOOK_PASS beside units/, written by the repair agent's setup) a playable copy passes only when it
    looks better than the build it started from: fewer of the model shop's models left unused, or, when none were
    unused, a better vision score. Otherwise the verdict is not-playable with the look notes as the detail."""
    mark = units.parent / "LOOK_PASS"
    if v.get("verdict") != "playable" or not mark.is_file():
        return v
    try:
        was = json.loads(mark.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return v
    from conductor import web3d_play
    before = set(was.get("unused") or [])
    now = {m["name"] for m in web3d_play.unused_models(v.get("models"))}
    score = ((v.get("visual") or {}).get("vlm") or {}).get("score")
    if before:
        # no model report at all (the page lost ProsperModels) is not an improvement
        better = bool(v.get("models")) and len(now) < len(before)
        why = f"still unused: {', '.join(sorted(now))}. In the running game `ProsperModels.used()` must list them: call `ProsperModels.make('<name>')` where each is created"
    else:
        better = score is None or was.get("vision") is None or score >= min(70, was["vision"] + 8)
        why = f"vision score {score}/100, was {was.get('vision')}: it must reach {min(70, (was.get('vision') or 0) + 8)}"
    if better:
        return v
    return {**v, "verdict": "not-playable", "gate_verdict": "ugly-look", "_look": was,
            "detail": "LOOK NOT FIXED YET (the game still plays, good): " + why + ". " + (v.get("look_fix") or "")}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("units")
    ap.add_argument("--platform", default="phaser+js")
    ap.add_argument("--family", default="")
    ap.add_argument("--mode", default="2d")
    a = ap.parse_args()
    v = check(Path(a.units).resolve(), a.platform, a.family, mode=a.mode)
    detail = v.get("detail", "") or ""
    if v.get("platform") == "godot":
        print(detail[:6000])
        print(f"REPAIR_CHECK_VERDICT: {v.get('verdict')}")
        return 0 if v.get("verdict") == "playable" else 1
    if v.get("gate_verdict") == "ugly-look":
        print(detail[:6000])
        print(f"REPAIR_CHECK_VERDICT: {v.get('verdict')}")
        return 1
    for line in detail.splitlines():
        if v.get("verdict") == "merge-failed" or any(k in line for k in ("VERDICT", "addon", "[game]", "PAGEERROR", "CONSOLE_ERRORS_JSON", a.family or "@@")):
            print(line[:2000])
    errs = v.get("console_errors_detail") or v.get("console_errors")
    if errs:
        print("ERRORS:", json.dumps(errs)[:6000])
    print(f"REPAIR_CHECK_VERDICT: {v.get('verdict')}")
    return 0 if v.get("verdict") == "playable" else 1


if __name__ == "__main__":
    sys.exit(main())

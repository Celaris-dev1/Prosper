"""Try scale-up add-ons on a seed template with the real play gate.

    venv/bin/python scripts/try_addons.py <seed_dir> <work_dir> [--scale medium|large] [--only id,id]
        [--addons-root <dir>]   (a workspace copy of conductor/addons)

Copies the seed's units to <work_dir>/units, regenerates its GameScene with the
add-on hooks (what every pipeline build gets), writes the selected add-ons
from conductor/addons/<family>/, bundles main.js with esbuild, serves it and
runs scripts/verify-play.cjs with GAME_FAMILY set. The seed's glue.ts is used
as-is, so it must already provide the add-ons' capabilities.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
BACKEND = HERE.parent
sys.path.insert(0, str(BACKEND))

from conductor import addons as A  # noqa: E402
from conductor import phaser_integration as P  # noqa: E402
from conductor.game_families import family_of  # noqa: E402


def _free_port() -> int:
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    p = s.getsockname()[1]
    s.close()
    return p


def regenerate_game_scene(units: Path, family: str = "") -> Path:
    gs = units / "integration_pass" / "integration_pass" / "scenes" / "GameScene.ts"
    src = gs.read_text(encoding="utf-8")
    key = re.search(r"super\((?:\{\s*key:\s*)?'([^']+)'", src).group(1)
    over = re.search(r"gameOver:.*?this\.finish\('([^']+)'", src).group(1)
    menu = re.search(r"toMenu:.*?this\.finish\('([^']+)'", src).group(1)
    ov = re.search(r"const OVERLAYS: string\[\] = \[([^\]]*)\]", src)
    overlays = re.findall(r"'([^']+)'", ov.group(1)) if ov else []
    gs.write_text(P._game("GameScene", key, over, menu, overlays, [], family), encoding="utf-8")
    return gs


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("seed")
    ap.add_argument("work")
    ap.add_argument("--scale", default="large")
    ap.add_argument("--only", default="")
    ap.add_argument("--no-play", action="store_true")
    ap.add_argument("--addons-root", default="", help="use <dir>/<family>/ instead of conductor/addons/")
    a = ap.parse_args()
    if a.addons_root:
        A.ROOT = Path(a.addons_root).resolve()

    seed, work = Path(a.seed).resolve(), Path(a.work).resolve()
    meta = json.loads((seed / "SKILL.json").read_text())
    family = family_of(meta.get("genre", ""))
    units = work / "units"
    shutil.rmtree(units, ignore_errors=True)
    shutil.copytree(seed / "units", units)
    chosen = A.select(family, a.scale, "")
    if a.only:
        want = [x.strip() for x in a.only.split(",") if x.strip()]
        chosen = [c for c in A.catalog(family) if c["id"] in want]
        for c in chosen:
            opts = dict((c.get("options") or {}).get("default", {}))
            opts.update((c.get("options") or {}).get(a.scale, {}))
            c["opts"] = opts
    print(f"family={family} scale={a.scale} add-ons={[c['id'] for c in chosen]}")

    regenerate_game_scene(units, family)
    ip = units / "integration_pass"
    for rel, body in A.files(chosen):
        p = ip / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(body, encoding="utf-8")

    entry = ip / "integration_pass" / "main.ts"
    r = subprocess.run(["npx", "--yes", "esbuild@0.24.0", str(entry), "--bundle", "--format=esm",
                        "--external:phaser", "--target=es2020", f"--outfile={units / 'main.js'}",
                        "--log-level=warning"], capture_output=True, text=True)
    if r.returncode != 0:
        print("BUNDLE FAILED\n" + r.stdout + r.stderr)
        return 2
    tsc = subprocess.run(["npx", "--yes", "-p", "typescript@5.6.3", "tsc", "--noEmit", "--skipLibCheck",
                          "--target", "es2020", "--moduleResolution", "bundler", "--module", "esnext",
                          "--strict", "false", "--noImplicitAny", "false",
                          *[str(p) for p in (ip / "integration_pass" / "addons").rglob("*.ts")]],
                         capture_output=True, text=True, cwd=str(units))
    errs = [l for l in (tsc.stdout + tsc.stderr).splitlines()
            if "error TS" in l and "addons/" in l and "TS2307" not in l]  # phaser types are not installed
    print("ADDON TYPECHECK: " + ("PASS" if not errs else "FAIL\n" + "\n".join(errs[:30])))
    print("BUNDLE OK ->", units / "main.js")
    if a.no_play:
        return 0 if not errs else 3

    port = _free_port()
    srv = subprocess.Popen(["npx", "--yes", "http-server", str(units), "-p", str(port), "-s", "-c-1"],
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
    try:
        time.sleep(3)
        env = {**os.environ, "BASE": f"http://127.0.0.1:{port}", "UNITS_DIR": str(units),
               "GAME_FAMILY": family, "NODE_PATH": "/opt/node22/lib/node_modules",
               "PLAYWRIGHT_CHROMIUM_PATH": os.environ.get("PLAYWRIGHT_CHROMIUM_PATH", "/opt/pw-browsers/chromium")}
        for k in ("GEMINI_API_KEY", "API_KEY_VISION"):
            env.pop(k, None)
        v = subprocess.run(["node", str(HERE / "verify-play.cjs"), "15000"], env=env,
                           capture_output=True, text=True, timeout=900)
        out = v.stdout + v.stderr
        for line in out.splitlines():
            if re.search(r"addon|VERDICT|PAGEERROR|\[game\]|\[addons\]|" + family, line):
                print(line[:400])
        return 0 if "VERDICT: PLAYABLE" in out and not errs else 1
    finally:
        try:
            os.killpg(srv.pid, 15)
        except Exception:
            pass


if __name__ == "__main__":
    sys.exit(main())

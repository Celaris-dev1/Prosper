#!/usr/bin/env python3
"""Boot a built release the way a customer would and check it answers. Standard library only.

    python scripts/release_smoke.py build/release/prosper [--python /path/to/python] [--port 8139]

Checks: the server starts, /health says release=true and setup_required, /setup serves the page, no developer bypass is active, and no
Python source of the product is on disk (apart from the launcher and the files the build listed as kept). Exit code 0 = good.
The python given needs Prosper's packages installed (CI installs them before calling this).
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path


def get(url: str, timeout: float = 5.0):
    try:
        with urllib.request.urlopen(url, timeout=timeout) as r:
            return r.status, r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, ""
    except (urllib.error.URLError, OSError):
        return 0, ""


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("release")
    ap.add_argument("--python", default=sys.executable)
    ap.add_argument("--port", type=int, default=8139)
    a = ap.parse_args()
    src_root = Path(a.release).resolve()
    problems: list[str] = []
    # Boot a hard-linked copy: the server writes logs, databases and bytecode next to its code, and none of that may land in the release being tested.
    work = tempfile.mkdtemp(prefix="prosper-smoke-tree-")
    root = Path(work) / "prosper"
    def _link(s: str, d: str):
        try:
            os.link(s, d)
        except OSError:
            import shutil
            shutil.copy2(s, d)
    import shutil
    shutil.copytree(src_root, root, copy_function=_link)

    manifest = json.loads((root / "BUILD.json").read_text()) if (root / "BUILD.json").is_file() else {}
    allowed = {m.replace("\\", "/") for m in manifest.get("uncompiled_modules", [])}
    left = [str(p.relative_to(root)).replace("\\", "/") for p in root.rglob("*.py")
            if p.relative_to(root).parts[0] != "scripts" and str(p.relative_to(root)).replace("\\", "/") not in allowed]
    if left:
        problems.append(f"{len(left)} unexpected .py source files, for example {left[:3]}")

    home = tempfile.mkdtemp(prefix="prosper-smoke-")
    os.environ["HOME"] = os.environ["USERPROFILE"] = home       # the launcher reads the home folder when it builds the server's environment
    for var in ("PROSPER_WORKSPACE_DIR", "PROSPER_DATA_DIR"):
        os.environ.pop(var, None)
    import importlib.util
    spec = importlib.util.spec_from_file_location("prosper_launcher_under_test", root / "scripts" / "prosper_launcher.py")
    launcher = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(launcher)
    env = launcher.server_env(a.port)                          # same environment the real launcher gives the server
    env.update({"HOME": home, "USERPROFILE": home, "PROSPER_WORKSPACE": os.path.join(home, "ws")})
    for var in ("PROSPER_DEV_MODE", "PROSPER_SKIP_LICENSE", "DEBUG", "PROSPER_RELEASE"):
        env.pop(var, None)
    log = open(os.path.join(home, "server.log"), "wb")
    proc = subprocess.Popen([a.python, "-m", "uvicorn", "main:app", "--host", "127.0.0.1", "--port", str(a.port)], cwd=str(root), env=env, stdout=log, stderr=subprocess.STDOUT)
    try:
        health = None
        for _ in range(90):
            if proc.poll() is not None:
                break
            code, body = get(f"http://127.0.0.1:{a.port}/health")
            if code == 200:
                health = json.loads(body)
                break
            time.sleep(1)
        if health is None:
            tail = Path(log.name).read_text(errors="replace")[-1500:]
            problems.append("the server did not come up:\n" + tail)
        else:
            if health.get("release") is not True:
                problems.append("/health does not say release=true")
            if health.get("setup_required") is not True:
                problems.append("a fresh install should say setup_required=true")
            code, body = get(f"http://127.0.0.1:{a.port}/setup")
            if code != 200 or "Prosper" not in body:
                problems.append(f"/setup did not serve the setup page (HTTP {code})")
            code, _ = get(f"http://127.0.0.1:{a.port}/api/conductor/projects")
            if code not in (401, 402, 403):
                problems.append(f"an API call without a licence answered HTTP {code}; it should be refused (401/402/403)")
    finally:
        proc.terminate()
        try:
            proc.wait(10)
        except subprocess.TimeoutExpired:
            proc.kill()
        log.close()
    shutil.rmtree(work, ignore_errors=True)
    if problems:
        print("SMOKE FAILED")
        for p in problems:
            print(" -", p)
        return 1
    print(f"SMOKE OK: {len(allowed)} modules kept as source by design, release=true, setup page served, unlicensed API refused")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

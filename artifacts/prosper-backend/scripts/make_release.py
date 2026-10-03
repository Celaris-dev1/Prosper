#!/usr/bin/env python3
"""Mark this tree as a release build and refuse to do it if the developer bypass is configured anywhere it could leak into the build.

    python scripts/make_release.py            # writes RELEASE next to main.py after the checks
    python scripts/make_release.py --check    # only the checks (exit 1 on a problem)
"""
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
problems = []

if os.getenv("PROSPER_DEV_MODE", "").lower() in ("1", "true", "yes"):
    problems.append("PROSPER_DEV_MODE is set in this environment")
for name in (".env", ".env.production", "docker-compose.prod.yml", "docker-compose.yml"):
    for base in (ROOT, ROOT.parent.parent):
        f = base / name
        if f.is_file() and re.search(r"^\s*-?\s*PROSPER_DEV_MODE\s*[=:]\s*['\"]?(1|true|yes)", f.read_text(errors="ignore"), re.I | re.M):
            problems.append(f"{f} turns PROSPER_DEV_MODE on")
if not (ROOT / "core" / "license_verifier.py").is_file():
    problems.append("core/license_verifier.py is missing: a release must check the licence")
for p in problems:
    print("RELEASE BLOCKED:", p)
if problems:
    sys.exit(1)
if "--check" not in sys.argv:
    (ROOT / "RELEASE").write_text("release build: the developer licence bypass is disabled\n")
    print("wrote", ROOT / "RELEASE")
print("release checks passed")

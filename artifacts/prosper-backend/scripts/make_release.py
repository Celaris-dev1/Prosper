#!/usr/bin/env python3
"""Mark this tree as a release build and refuse to do it if the developer bypass is configured anywhere it could leak into the build.

    python scripts/make_release.py            # writes RELEASE next to main.py after the checks
    python scripts/make_release.py --check    # only the checks (exit 1 on a problem)
    python scripts/make_release.py --strict   # a real release: also needs the shipped licence and pack-signing public keys, and no private key anywhere in the repo
"""
import os
import re
import sys
from pathlib import Path

ROOT = Path(os.getenv("PROSPER_RELEASE_ROOT") or Path(__file__).resolve().parents[1])      # the backend folder (an override is for tests)
REPO = Path(os.getenv("PROSPER_RELEASE_REPO") or ROOT.parent.parent)
problems = []

if os.getenv("PROSPER_DEV_MODE", "").lower() in ("1", "true", "yes"):
    problems.append("PROSPER_DEV_MODE is set in this environment")
for name in (".env", ".env.production", "docker-compose.prod.yml", "docker-compose.yml"):
    for base in (ROOT, REPO):
        f = base / name
        if f.is_file() and re.search(r"^\s*-?\s*PROSPER_DEV_MODE\s*[=:]\s*['\"]?(1|true|yes)", f.read_text(errors="ignore"), re.I | re.M):
            problems.append(f"{f} turns PROSPER_DEV_MODE on")
if not (ROOT / "core" / "license_verifier.py").is_file():
    problems.append("core/license_verifier.py is missing: a release must check the licence")
STRICT = "--strict" in sys.argv     # a real release: the licence key must be shipped and no private key may be anywhere near the tree
if STRICT:
    key = ROOT / "core" / "license_public_key.pem"
    if not key.is_file() or b"BEGIN PUBLIC KEY" not in key.read_bytes():
        problems.append("core/license_public_key.pem is missing: run `python scripts/license_tool.py keygen --private <a path outside the repo>` and commit the public key")
    if not (ROOT / "conductor" / "packs" / "pack_signing_public.pem").is_file():
        problems.append("conductor/packs/pack_signing_public.pem is missing: run `python -m conductor.packs keygen --out <a path outside the repo>` and commit the public key")
    import subprocess
    try:
        tracked = subprocess.run(["git", "-C", str(REPO), "ls-files", "-z"], capture_output=True, timeout=60, check=True).stdout.decode().split("\0")
        files = [REPO / t for t in tracked if t]
    except Exception:                                    # not a git checkout: walk the tree (skipping dependencies)
        files = [f for f in REPO.rglob("*") if ".git" not in f.parts and "node_modules" not in f.parts]
    for f in files:
        if f.is_file() and f.stat().st_size < 200_000 and f.suffix in (".pem", ".key", ".env", ".txt", ".json", ".py", ".md", ".yml", ".cjs", ".js", ".ts"):
            try:
                text = f.read_text(errors="ignore")
            except OSError:
                continue
            if ("BEGIN PRIVATE KEY" in text or "BEGIN RSA PRIVATE KEY" in text or "BEGIN OPENSSH PRIVATE KEY" in text) and f.name not in ("make_release.py", "license_tool.py") and "test" not in f.name:
                problems.append(f"{f.relative_to(REPO)} contains a private key: remove it and treat the key as leaked")
    for name in ("STRIPE_WEBHOOK_SECRET", "STRIPE_SECRET_KEY", "PROSPER_LICENSE_PRIVATE_KEY_PATH"):
        if os.getenv(name):
            problems.append(f"{name} is set in this environment: owner-server secrets must not be baked into a customer build")
for p in problems:
    print("RELEASE BLOCKED:", p)
if problems:
    sys.exit(1)
if "--check" not in sys.argv:
    (ROOT / "RELEASE").write_text("release build: the developer licence bypass is disabled\n")
    print("wrote", ROOT / "RELEASE")
print("release checks passed")

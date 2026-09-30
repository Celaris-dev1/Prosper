"""Make a skill seed runnable: bundle its TypeScript entry to units/main.js
with esbuild (Phaser left external, resolved by the page's import map) and
drop in the vendored Phaser build plus the merger's phaser-shim.js — the same
boot shape every merged Prosper browser game uses.

    python -m conductor.skill_seeds.build_seed conductor/skill_seeds/phaser__platformer__small
"""
from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path


THREE_VERSION = "0.170.0"


def build_threejs(seed_dir: Path) -> Path:
    """Bundle a three.js seed (three included) into units/main.js. three is fetched once into a cache dir."""
    import os
    import tempfile
    units = Path(seed_dir) / "units"
    cache = Path(os.environ.get("PROSPER_THREE_CACHE") or Path(tempfile.gettempdir()) / f"prosper_three_{THREE_VERSION}")
    if not (cache / "node_modules" / "three").is_dir():
        cache.mkdir(parents=True, exist_ok=True)
        subprocess.run(["npm", "install", "--no-audit", "--no-fund", "--prefix", str(cache), f"three@{THREE_VERSION}"], check=True)
    gen = Path(__file__).resolve().parents[2] / "scaffolds" / "celaris" / "clients" / "js" / "api.js"
    if gen.is_file() and (units / "net_client").is_dir():
        shutil.copyfile(gen, units / "net_client" / "api.js")   # generated from the backend schema
    out = units / "main.js"
    env = dict(os.environ, NODE_PATH=str(cache / "node_modules"))
    subprocess.run(
        ["npx", "--yes", "esbuild@0.24.0", str(units / "integration_pass" / "main.js"), "--bundle", "--format=esm",
         "--minify", "--target=es2020", f"--outfile={out}", "--log-level=warning"],
        check=True, env=env,
    )
    return out


def build(seed_dir: Path) -> Path:
    import json
    meta = Path(seed_dir) / "SKILL.json"
    if meta.is_file() and json.loads(meta.read_text(encoding="utf-8")).get("platform") == "threejs":
        return build_threejs(seed_dir)
    from core.game_system_merger import _VENDORED_PHASER_PATH, _phaser_shim_source

    units = Path(seed_dir) / "units"
    # Generated-layout seeds (medium) nest the entry one level deeper.
    entry = units / "integration_pass" / "integration_pass" / "main.ts"
    if not entry.is_file():
        entry = units / "integration_pass" / "main.ts"
    out = units / "main.js"
    subprocess.run(
        ["npx", "--yes", "esbuild@0.24.0", str(entry), "--bundle", "--format=esm",
         "--external:phaser", "--target=es2020", f"--outfile={out}", "--log-level=warning"],
        check=True,
    )
    shutil.copyfile(_VENDORED_PHASER_PATH, units / "phaser.min.js")
    (units / "phaser-shim.js").write_text(_phaser_shim_source(), encoding="utf-8")
    return out


if __name__ == "__main__":
    print(build(Path(sys.argv[1] if len(sys.argv) > 1 else Path(__file__).parent / "phaser__platformer__small")))

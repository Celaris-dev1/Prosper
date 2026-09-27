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


def build(seed_dir: Path) -> Path:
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

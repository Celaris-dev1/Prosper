"""Give every Phaser seed the rotate hint (core/web_templates/prosper-rotate.js): a landscape canvas on an upright phone is drawn at
about 40%, so the seed asks the player to turn the phone. The pipeline does the same for generated builds
(core.game_system_merger.add_rotate_hint); this brings the checked-in seeds in line. Idempotent.

    python -m conductor.skill_seeds.add_rotate
"""
from __future__ import annotations

from pathlib import Path

from core.game_system_merger import ROTATE_FILE, add_rotate_hint

SEEDS = Path(__file__).resolve().parent


def main() -> int:
    n = 0
    for d in sorted(SEEDS.glob("phaser__*")):
        idx = d / "units" / "index.html"
        if not idx.is_file():
            continue
        tree = add_rotate_hint({"index.html": idx.read_text(encoding="utf-8")})
        if ROTATE_FILE in tree:
            idx.write_text(tree["index.html"], encoding="utf-8")
            (d / "units" / ROTATE_FILE).write_text(tree[ROTATE_FILE], encoding="utf-8")
            n += 1
    print(f"{n} Phaser seeds carry the rotate hint")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

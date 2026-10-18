#!/usr/bin/env python3
"""Copy template seeds to a staging folder the way a finished build is packaged: the pipeline's own scripts (rotate hint, touch, 2D look) are
injected into index.html by core.game_system_merger.add_rotate_hint. visual_capture.cjs then serves <stage>/<seed>/units.

    python scripts/visual_stage.py <stageDir> [seed ...]
"""
import shutil, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from core.game_system_merger import add_rotate_hint  # noqa: E402


def main() -> int:
    stage = Path(sys.argv[1]); only = sys.argv[2:]
    seeds = ROOT / "conductor" / "skill_seeds"
    names = only or sorted(d.name for d in seeds.glob("phaser__*") if (d / "units" / "index.html").is_file())
    for n in names:
        src, dst = seeds / n / "units", stage / n / "units"
        if dst.exists():
            shutil.rmtree(dst)
        shutil.copytree(src, dst)
        tree = {"index.html": (dst / "index.html").read_text(encoding="utf-8")}
        out = add_rotate_hint(tree)
        for name, text in out.items():
            (dst / name).write_text(text, encoding="utf-8")
    print(f"staged {len(names)} seeds in {stage}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""Merge the intsynth runs into one training set: re-gate every row with the current gate (imports resolve, exports exist, at least half of the
dependency units are wired), cap rows per game so the model learns the rule and not the 72 games, drop near-duplicates, split train/val by game.

  python scripts/intsynth_build.py --out /workspace/training/intsynth [--cap-unit 8 --cap-fix 5]
"""
from __future__ import annotations

import argparse
import glob
import gzip
import hashlib
import json
import random
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from intsynth_lib import gate

HERE = Path(__file__).resolve().parent.parent


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", default=str(HERE / "swarm/intsynth/out"))
    ap.add_argument("--contexts", default=str(HERE / "swarm/intsynth/contexts.jsonl.gz"))
    ap.add_argument("--out", required=True)
    ap.add_argument("--cap-unit", type=int, default=8)
    ap.add_argument("--cap-fix", type=int, default=5)
    ap.add_argument("--val-games", type=float, default=0.1)
    a = ap.parse_args()
    ctx = {json.loads(l)["project"]: json.loads(l) for l in gzip.open(a.contexts, "rt")}
    games = sorted(ctx)
    random.Random(11).shuffle(games)
    val_games = set(games[:max(1, int(len(games) * a.val_games))])
    report, final = {}, defaultdict(list)
    for kind, cap in (("integration_unit", a.cap_unit), ("integration_fix", a.cap_fix)):
        rows = [json.loads(l) for f in sorted(glob.glob(f"{a.runs}/*/{kind}.jsonl") + glob.glob(f"{a.runs}/*/game_{kind}.jsonl")) for l in open(f)]
        per, seen, kept, regated_out = Counter(), set(), [], 0
        random.Random(5).shuffle(rows)
        for r in rows:
            p = r["meta"]["project"]
            c = ctx.get(p)
            # rows without a stored context (River out/c, Haiku game rows) were already gated when written; the playtest filter ran on the games
            ok = True if c is None else gate(r["messages"][-1]["content"], c["dep_files"], units=[u["unit"] for u in c["deps"]])[0]
            if not ok:
                regated_out += 1
                continue
            h = hashlib.sha1(re.sub(r"\W+", "", r["messages"][-1]["content"]).encode()).hexdigest()
            if h in seen or per[p] >= cap:
                continue
            seen.add(h)
            per[p] += 1
            kept.append(r)
        report[kind] = {"read": len(rows), "failed_current_gate": regated_out, "kept": len(kept), "games": len(per)}
        for r in kept:
            final["val" if r["meta"]["project"] in val_games else "train"].append(r)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    for split, rows in final.items():
        random.Random(3).shuffle(rows)
        with open(out / f"prosper-intsynth.{split}.jsonl", "w") as f:
            for r in rows:
                f.write(json.dumps(r) + "\n")
    report["train_rows"], report["val_rows"], report["val_games"] = len(final["train"]), len(final["val"]), sorted(val_games)
    (out / "manifest.json").write_text(json.dumps(report, indent=1))
    print(json.dumps({k: v for k, v in report.items() if k != "val_games"}, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())

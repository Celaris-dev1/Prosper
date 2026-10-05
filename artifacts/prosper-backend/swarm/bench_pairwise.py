"""Blind pairwise comparison of two builds of the same spec; appends to the pairwise ledger.

    python swarm/bench_pairwise.py PID_FIRST PID_SECOND [--brief "..."]  [--repeat 2]

`first` is the incumbent/baseline, `second` the challenger. Each repeat reshuffles A/B, and the ledger
row keeps every repeat plus whether they agree: a judge that flips with position is not measuring.
Rows are metrics and defect text only (/workspace/swarm/ledger/pairwise.jsonl, append-only).
"""
import argparse
import json
import random
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from conductor.judging import blind, frames  # noqa: E402

PROJECTS = Path("/workspace/projects")
LEDGER = Path("/workspace/swarm/ledger/pairwise.jsonl")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("first")
    ap.add_argument("second")
    ap.add_argument("--brief", default="")
    ap.add_argument("--repeat", type=int, default=2)
    a = ap.parse_args()
    stamp = time.strftime("%Y%m%dT%H%M%S")
    ev = {}
    for label, pid in (("first", a.first), ("second", a.second)):
        ev[label] = frames.capture(PROJECTS / pid / "units", PROJECTS / pid / "judge_frames" / f"pair_{stamp}")
    runs = [blind.compare(ev["first"], ev["second"], a.brief, rng=random.Random(i)).to_dict() for i in range(a.repeat)]
    measured = [r for r in runs if r["measured"]]
    winners = {r["winner"] for r in measured}
    row = {"at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "first": a.first, "second": a.second,
           "runs": runs, "agree": len(measured) == len(runs) and len(winners) == 1,
           "winner": winners.pop() if len(measured) == len(runs) and len(winners) == 1 else None}
    LEDGER.parent.mkdir(parents=True, exist_ok=True)
    with LEDGER.open("a") as f:
        f.write(json.dumps(row) + "\n")
    print(json.dumps({k: row[k] for k in ("first", "second", "winner", "agree")}))
    return 0


if __name__ == "__main__":
    sys.exit(main())

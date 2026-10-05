"""Benchmark report with honest error bars (Wilson intervals): python swarm/report.py [--holdout]

Reads the swarm state and the reviewer ledger and prints, per family and overall:
  gate pass rate (what the play gate said), reviewed-working rate (what a reviewer who looked at the
  frames said, among gate-passed builds), and the gap between them.
"""
import json
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from conductor import stats  # noqa: E402

LEDGER = Path("/workspace/swarm/ledger/reviews.jsonl")


def rows():
    last = {}
    if LEDGER.is_file():
        for line in LEDGER.read_text().splitlines():
            try:
                r = json.loads(line)
            except ValueError:
                continue
            last[r.get("pid")] = r        # the newest review of a build wins
    return list(last.values())


def table(groups):
    out = []
    for fam, rs in sorted(groups.items()):
        gate = [r for r in rs if r.get("gate_outcome") == "passed"]
        meas = [r for r in gate if r.get("review", {}).get("measured")]
        ok = [r for r in meas if r["review"].get("works") is True]
        out.append((fam, len(rs), stats.rate(len(gate), len(rs)), stats.rate(len(ok), len(meas))))
    return out


def main() -> int:
    rs = rows()
    groups = defaultdict(list)
    for r in rs:
        groups[r.get("family") or "?"].append(r)
        groups["ALL"].append(r)
    print(f"{'family':<14}{'builds':>7}  {'gate pass':<26}reviewed working (of gate-passed)")
    for fam, n, g, w in table(groups):
        print(f"{fam:<14}{n:>7}  {g:<26}{w}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

"""Choose the benchmark holdout: specs that no pipeline fix is ever traced against.

    python swarm/holdout.py [--n 30]

Picks `n` specs from those not yet built, stratified by (family, size) and ordered by a hash of the
title so the choice is deterministic, and writes /workspace/swarm/holdout.json (spec indices). The
swarm runner skips them in normal runs and builds them only with `--only-holdout`, once, after the
pipeline is frozen. Every other spec is `dev`; those already built or traced are labelled
`dev-tuned` in /workspace/swarm/exposure.json. Rule: a failure on a holdout spec is reported but never
traced into a fix; reproduce it on a dev spec first.
"""
import argparse
import hashlib
import json
from collections import defaultdict
from pathlib import Path

SW = Path("/workspace/swarm")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=30)
    a = ap.parse_args()
    specs = json.loads((SW / "specs.json").read_text())
    state = json.loads((SW / "state.json").read_text()) if (SW / "state.json").is_file() else {}
    built = {int(k) for k in state}
    strata = defaultdict(list)
    for i, s in enumerate(specs):
        if i not in built:
            strata[(s.get("_family"), s.get("_size"))].append(i)
    key = lambda i: hashlib.sha1(specs[i]["title"].encode()).hexdigest()
    picked, rounds = [], 0
    pools = {k: sorted(v, key=key) for k, v in strata.items()}
    while len(picked) < a.n and any(pools.values()):
        for k in sorted(pools, key=str):
            if pools[k] and len(picked) < a.n:
                picked.append(pools[k].pop(0))
        rounds += 1
    holdout = sorted(picked)
    (SW / "holdout.json").write_text(json.dumps(holdout))
    exposure = {str(i): ("holdout" if i in holdout else "dev-tuned" if i in built else "dev") for i in range(len(specs))}
    (SW / "exposure.json").write_text(json.dumps(exposure, indent=0))
    by = defaultdict(int)
    for i in holdout:
        by[(specs[i].get("_family"), specs[i].get("_size"))] += 1
    print(f"holdout {len(holdout)} of {len(specs)}: {dict(by)}")


if __name__ == "__main__":
    main()

"""Review finished builds with the judging layer and append one record per build to a ledger.

    python swarm/judge_builds.py [--state /workspace/swarm/state.json] [--only passed] [--limit N] [--redo]

The ledger (/workspace/swarm/ledger/reviews.jsonl) is append-only JSONL, metrics and defect text only:
one row per review with the build's id, spec index, the judge mode and the record. A build already in
the ledger is skipped unless --redo is given. Frames are kept under each project's judge_frames/.
"""
import argparse
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from conductor.judging import gate  # noqa: E402

LEDGER = Path("/workspace/swarm/ledger/reviews.jsonl")
PROJECTS = Path("/workspace/projects")


def done_ids() -> set:
    if not LEDGER.is_file():
        return set()
    out = set()
    for line in LEDGER.read_text().splitlines():
        try:
            out.add(json.loads(line)["pid"])
        except (ValueError, KeyError):
            pass
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--state", default="/workspace/swarm/state.json")
    ap.add_argument("--only", default="passed")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--redo", action="store_true")
    a = ap.parse_args()
    state = json.loads(Path(a.state).read_text())
    seen = set() if a.redo else done_ids()
    LEDGER.parent.mkdir(parents=True, exist_ok=True)
    n = 0
    for idx, e in sorted(state.items(), key=lambda kv: int(kv[0])):
        if e.get("outcome") != a.only or e["pid"] in seen:
            continue
        units = PROJECTS / e["pid"] / "units"
        if not (units / "index.html").is_file():
            continue
        rec = gate.judge_build(units, e.get("title", ""), family=e.get("family") or "")
        row = {"at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "idx": int(idx), "pid": e["pid"],
               "title": e.get("title"), "family": e.get("family"), "size": e.get("size"), "source": "swarm",
               "pre_fix": e.get("pre_fix"), "gate_outcome": e.get("outcome"), "review": rec}
        with LEDGER.open("a") as f:
            f.write(json.dumps(row) + "\n")
        print(f"#{idx} {e.get('title')}: works={rec.get('works')} defects={len(rec.get('defects') or [])} measured={rec.get('measured')}", flush=True)
        n += 1
        if a.limit and n >= a.limit:
            break
    return 0


if __name__ == "__main__":
    sys.exit(main())

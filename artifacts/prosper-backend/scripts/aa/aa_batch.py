"""Run a batch of AA test briefs through the real pipeline, unattended, then measure each result against the AA bar.

    python scripts/aa/aa_batch.py --ids aa01,aa02 --tag r1 [--parallel 4] [--max-hours 2] [--eval-only]

Needs the Prosper server running (it is the pipeline). Results append to $AA_OUT/results.jsonl (default
/workspace/aa/results.jsonl): one line per brief with the build verdict, the AA verdict, scores and the judges' fixes.
Nothing in a build is touched by hand: this is the measurement the owner's goal counts.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
BACKEND = HERE.parents[1]
sys.path.insert(0, str(HERE))
import aa_eval  # noqa: E402

OUT = Path(os.environ.get("AA_OUT", "/workspace/aa"))
WS = Path(os.environ.get("PROSPER_WORKSPACE", "/workspace"))


def pid_of(title: str) -> str:
    return hashlib.md5(title.encode()).hexdigest()[:8]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--ids", default="")
    ap.add_argument("--tag", default=time.strftime("%m%d-%H%M"))
    ap.add_argument("--parallel", type=int, default=4)
    ap.add_argument("--max-hours", type=float, default=2.0)
    ap.add_argument("--eval-only", action="store_true")
    a = ap.parse_args()
    briefs = json.loads((HERE / "briefs.json").read_text())
    if a.ids:
        want = set(a.ids.split(","))
        briefs = [b for b in briefs if b["_id"] in want]
    OUT.mkdir(parents=True, exist_ok=True)
    run = OUT / a.tag
    run.mkdir(parents=True, exist_ok=True)
    specs = [{**b, "platform": "threejs"} for b in briefs]
    (run / "specs.json").write_text(json.dumps(specs, indent=1))
    if not a.eval_only:
        subprocess.run([sys.executable, str(BACKEND / "scripts" / "swarm_run.py"), "--specs", str(run / "specs.json"),
                        "--state", str(run / "state.json"), "--parallel", str(a.parallel), "--holdout", "",
                        "--max-hours", str(a.max_hours)], cwd=str(BACKEND))
    n_aa = 0
    with (OUT / "results.jsonl").open("a") as fh:
        for b in briefs:
            pid = pid_of(b["title"])
            units = WS / "projects" / pid / "units"
            rec = {"tag": a.tag, "id": b["_id"], "pid": pid, "title": b["title"], "at": time.strftime("%Y-%m-%d %H:%M")}
            if not (units / "index.html").is_file():
                rec.update(aa=False, why="no build")
            else:
                r = aa_eval.evaluate(units, b["description"], run / pid)
                rec.update(aa=r["aa"], score=r.get("score"), cats=r.get("cats"), hud=r["capture"].get("hud"),
                           why=r.get("why"), fixes=r.get("fixes", [])[:6])
            n_aa += bool(rec.get("aa"))
            fh.write(json.dumps(rec) + "\n")
            print(f"{b['_id']} {pid} AA={rec.get('aa')} score={rec.get('score')} {rec.get('why', '')[:160]}", flush=True)
    print(f"AA {n_aa}/{len(briefs)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""Build integration-unit contexts from the exported training data: for every project that has an integration_pass unit and at least two
dependency units, record the game spec, each dependency unit's files with their export lines, and the reference integration unit.

  python scripts/intsynth_contexts.py --src /workspace/training/all/prosper-all.clean.jsonl --out swarm/intsynth/contexts.jsonl.gz
"""
from __future__ import annotations

import argparse
import gzip
import json
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from intsynth_lib import CODE_EXT, SKIP_PATHS, export_lines, gate, parse_blocks


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", nargs="+", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    by: dict[str, list[dict]] = defaultdict(list)
    for src in a.src:
        for line in open(src):
            r = json.loads(line)
            m = r["meta"]
            if m.get("type") in ("unit_build", "integration_unit") and m.get("project"):
                by[m["project"]].append(r)
    n = ref_ok = 0
    with gzip.open(a.out, "wt") as out:
        for project, rows in by.items():
            integ = [r for r in rows if r["meta"].get("unit") == "integration_pass"]
            deps = {}
            for r in rows:
                u = r["meta"].get("unit")
                if u and u != "integration_pass" and u not in deps:
                    deps[u] = r
            if not integ or len(deps) < 2:
                continue
            dep_files: dict[str, str] = {}
            dep_units = []
            for u, r in deps.items():
                files = {p: c for p, c in parse_blocks(r["messages"][-1]["content"]).items() if p not in SKIP_PATHS}
                dep_files.update({f"{u}/{p}": c for p, c in files.items()})
                dep_units.append({"unit": u, "files": {p: export_lines(c) for p, c in files.items() if p.endswith(CODE_EXT)}})
            ref = integ[0]["messages"][-1]["content"]
            ok, _ = gate(ref, dep_files)
            ref_ok += ok
            out.write(json.dumps({"project": project, "platform": integ[0]["meta"].get("platform"), "genre": integ[0]["meta"].get("genre"),
                                  "system": integ[0]["messages"][0]["content"], "spec": integ[0]["messages"][1]["content"], "deps": dep_units,
                                  "dep_files": dep_files, "reference": ref, "reference_passes_gate": ok}) + "\n")
            n += 1
    print(f"{n} contexts; the reference integration unit passes the gate in {ref_ok}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

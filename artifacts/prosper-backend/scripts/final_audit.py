#!/usr/bin/env python3
"""Re-check every finished build of a swarm run against its brief, outside the pipeline's own gates.

  python scripts/final_audit.py --specs specs50.json --state state_final.json --out audit.json [--shots dir]

For each passed build: the title/text lint on its source, then the browser capture (menu, start, two moments of play) with the on-screen
text lint and a vision model's brief-match verdict. ok is True (clean), False (flagged, with notes) or None (could not be measured).
Resumable: builds already in --out are skipped.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from conductor import brief_lint, brief_vision


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--specs", required=True)
    ap.add_argument("--state", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--shots", default="")
    ap.add_argument("--projects", default="/workspace/projects")
    a = ap.parse_args()
    specs = json.loads(Path(a.specs).read_text())
    st = json.loads(Path(a.state).read_text())
    out_p = Path(a.out)
    res = json.loads(out_p.read_text()) if out_p.is_file() else {}
    known = brief_lint.known_titles()
    for i, v in sorted(st.items(), key=lambda kv: int(kv[0])):
        if v.get("outcome") != "passed" or v["pid"] in res:
            continue
        units = Path(a.projects) / v["pid"] / "units"
        spec = specs[int(i)]
        keep = Path(a.shots) / v["pid"] if a.shots else None
        try:
            lint = brief_lint.lint(units, spec["title"], known)
            vis = brief_vision.check(units, spec["title"], spec.get("description", ""), keep)
            notes = [f"{f['check']}: {f.get('text', '')}" for f in lint["findings"][:4]] + list(vis.get("notes", []))[:4]
            ok = None if vis["ok"] is None and lint["ok"] else (False if (not lint["ok"] or vis["ok"] is False) else True)
            res[v["pid"]] = {"title": spec["title"], "ok": ok, "lint_ok": lint["ok"], "vision_ok": vis["ok"], "match": vis.get("match"), "notes": notes}
        except Exception as e:                                       # a broken audit is "unmeasured", never a pass
            res[v["pid"]] = {"title": spec["title"], "ok": None, "notes": [f"audit error: {type(e).__name__}: {e}"[:200]]}
        out_p.write_text(json.dumps(res, indent=1))
        print(spec["title"], "->", res[v["pid"]]["ok"], flush=True)


if __name__ == "__main__":
    main()

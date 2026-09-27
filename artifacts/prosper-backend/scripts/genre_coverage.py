"""Family coverage report: how many realistic game requests land in a
core-loop family, and how many of those families already have a template.

    venv/bin/python scripts/genre_coverage.py
"""
from __future__ import annotations

import collections
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from conductor.game_families import FAMILIES, family_of  # noqa: E402

CORPUS = Path(__file__).with_name("genre_prompts.jsonl")
SEEDS = Path(__file__).resolve().parent.parent / "conductor" / "skill_seeds"


def main() -> None:
    rows = [json.loads(l) for l in CORPUS.read_text().splitlines() if l.strip()]
    seeded = {family_of(json.loads((d / "SKILL.json").read_text()).get("genre", ""))
              for d in SEEDS.iterdir() if (d / "SKILL.json").is_file()}
    got = collections.Counter()
    miss = []
    wrong = []
    for r in rows:
        fam = family_of(r.get("genre", ""), r["prompt"])
        got[fam] += 1
        if fam == "unknown":
            miss.append(r["prompt"])
        elif r.get("expect") and r["expect"] != fam:
            wrong.append((r["expect"], fam, r["prompt"]))
    n = len(rows)
    covered = sum(v for k, v in got.items() if k in seeded)
    print(f"{n} prompts; classified {n - got['unknown']} ({100 * (n - got['unknown']) // n}%); "
          f"misclassified {len(wrong)}; with a template today {covered} ({100 * covered // n}%)")
    for fam in list(FAMILIES) + ["unknown"]:
        print(f"  {fam:20s} {got[fam]:3d}  {'template' if fam in seeded else ''}")
    for e, f, p in wrong:
        print(f"  WRONG expect={e} got={f}: {p[:90]}")
    for p in miss:
        print(f"  UNKNOWN: {p[:90]}")


if __name__ == "__main__":
    main()

"""Re-score a swarm state file with the brief-match lint: how many 'passed' builds really show their own title?

    python swarm/brief_rescore.py /workspace/baseline/stateC.json
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from conductor import brief_lint  # noqa: E402
from conductor.stats import wilson  # noqa: E402

PROJECTS = Path("/workspace/projects")


def main(state: str) -> int:
    d = json.loads(Path(state).read_text())
    known = brief_lint.known_titles()
    passed = clean = 0
    for v in sorted(d.values(), key=lambda x: x["title"]):
        if v.get("outcome") != "passed":
            print(f"{v['title']:<42} {v.get('outcome', '?')}")
            continue
        passed += 1
        r = brief_lint.lint(PROJECTS / v["pid"] / "units", v["title"], known)
        clean += r["ok"]
        why = "; ".join(f"{f['check']}: {f['text'][:40]}" for f in r["findings"][:2])
        print(f"{v['title']:<42} passed  lint={'ok' if r['ok'] else 'FAIL'}  {why}")
    n = len(d)
    print(f"\nplay-gate passed {passed}/{n}; passed AND own-title clean {clean}/{n}  Wilson95 {tuple(round(x, 2) for x in wilson(clean, n))}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))

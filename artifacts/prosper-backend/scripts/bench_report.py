#!/usr/bin/env python3
"""Per-build and per-family numbers for a finished swarm run: outcome, wall time, rounds, models, assets.

  python scripts/bench_report.py --specs /workspace/final/specs50.json --state /workspace/final/state_final.json \
      [--audit /workspace/final/audit.json] --out /workspace/final/report

Writes <out>.json (every number, per build) and <out>.md (the public tables). Reads only: the swarm state file, the conductor event
log, the LLM usage log (PROSPER_LLM_USAGE_LOG) and each project's asset manifest. The "audited" column, when --audit is given, comes
from scripts/final_audit.py, which re-checks the finished builds independently of the pipeline's own gates.
"""
from __future__ import annotations

import argparse
import collections
import json
import math
import os
import sqlite3
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

DB = os.getenv("PROSPER_CONDUCTOR_DB", "/workspace/conductor/state.db")
USAGE = os.getenv("PROSPER_LLM_USAGE_LOG", "/workspace/llm_usage.jsonl")
PROJECTS = Path(os.getenv("PROSPER_PROJECTS_DIR", "/workspace/projects"))
AUDIO = {".ogg", ".mp3", ".wav", ".m4a"}
IMAGE = {".png", ".jpg", ".jpeg", ".gif", ".webp", ".svg"}
MODEL3D = {".glb", ".gltf", ".obj", ".fbx"}


def wilson(k: int, n: int, z: float = 1.96) -> tuple:
    if n == 0:
        return (0.0, 0.0)
    p = k / n
    d = 1 + z * z / n
    c = p + z * z / (2 * n)
    m = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return ((c - m) / d, (c + m) / d)


def _ts(s: str) -> float:
    return time.mktime(time.strptime(s, "%Y-%m-%d %H:%M:%S")) - time.timezone


def events(pid: str, since: float = 0.0) -> List[tuple]:
    con = sqlite3.connect(f"file:{DB}?mode=ro", uri=True, timeout=30)
    try:
        rows = con.execute("select kind,payload,created_at from events where project_id=? order by id", (pid,)).fetchall()
    finally:
        con.close()
    return [r for r in rows if _ts(r[2]) >= since]


def _load(p: str) -> Any:
    try:
        return json.loads(p)
    except (TypeError, ValueError):
        return {}


def usage_by_build() -> Dict[str, List[dict]]:
    out: Dict[str, List[dict]] = collections.defaultdict(list)
    f = Path(USAGE)
    if f.is_file():
        for line in f.read_text(encoding="utf-8", errors="replace").splitlines():
            try:
                d = json.loads(line)
            except ValueError:
                continue
            if d.get("build"):
                out[d["build"]].append(d)
    return out


def assets_of(pid: str) -> Dict[str, Any]:
    units = PROJECTS / pid / "units"
    a: Dict[str, Any] = {"images": 0, "models": 0, "audio": 0, "sourced": 0, "generated": 0, "fallback": 0, "generators": {}, "sources": {}, "licences": {}}
    if units.is_dir():
        for p in units.rglob("*"):
            if p.is_file() and "node_modules" not in p.parts:
                e = p.suffix.lower()
                a["images"] += e in IMAGE
                a["models"] += e in MODEL3D
                a["audio"] += e in AUDIO
    mf = units / "asset_manifest" / "assets" / "manifest.json"
    try:
        m = json.loads(mf.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return a
    gens = collections.Counter()
    srcs = collections.Counter()
    lic = collections.Counter()
    for s in m.get("sourced", []):
        pack = str(s.get("meta_pack_name") or "")
        if pack.startswith("Generated:") or str(s.get("meta_license")) == "generated":
            a["generated"] += 1
            gens[pack.replace("Generated:", "").strip() or "generated"] += 1
        else:
            a["sourced"] += 1
            srcs[str(s.get("meta_source") or "?")] += 1
        lic[str(s.get("meta_license") or "?")] += 1
    a["fallback"] = len(m.get("fallbacks", []))
    a["generators"], a["sources"], a["licences"] = dict(gens), dict(srcs), dict(lic)
    return a


def build_row(i: str, v: dict, gaps: List[list]) -> Dict[str, Any]:
    pid = v["pid"]
    ev = events(pid, v.get("submitted", 0) - 10)
    kinds = collections.Counter(k for k, _, _ in ev)
    plays = [(_load(p), t) for k, p, t in ev if k == "browser.play"]
    first = _ts(ev[0][2]) if ev else v.get("submitted", 0)
    last = _ts(ev[-1][2]) if ev else first
    down = sum(max(0.0, min(b, last) - max(a, first)) for a, b in gaps)
    wall = max(0.0, last - first - down)
    rr = [_load(p) for k, p, _ in ev if k == "repair.round"]
    qf = [_load(p) for k, p, _ in ev if k == "repair.quickfix"]
    units_started = collections.Counter()
    for k, p, _ in ev:
        if k == "unit.start":
            units_started[_load(p).get("unit_id") or "?"] += 1
    brief = {"lint_fail": sum(1 for k, p, _ in ev if k == "brief.lint" and not _load(p).get("ok")),
             "titlefix": kinds["brief.titlefix"],
             "vision_fail": sum(1 for k, p, _ in ev if k == "brief.vision" and _load(p).get("ok") is False),
             "vision_ok": sum(1 for k, p, _ in ev if k == "brief.vision" and _load(p).get("ok") is True),
             "vision_unmeasured": sum(1 for k, p, _ in ev if k == "brief.vision" and _load(p).get("ok") is None)}
    return {"index": int(i), "pid": pid, "title": v.get("title"), "kind": "3D" if "3D" in str(v.get("title")) else "2D",
            "family": v.get("family"), "size": v.get("size"), "outcome": v.get("outcome") or "running", "why": v.get("why", ""),
            "wall_minutes": round(wall / 60, 1), "events": len(ev),
            "unit_builds": sum(units_started.values()), "unit_regens": sum(max(0, n - 1) for n in units_started.values()),
            "play_gate_runs": len(plays), "play_gate_failures": sum(1 for p, _ in plays if p.get("verdict") != "playable"),
            "repair_rounds": len(rr), "repair_runs": kinds["repair.begin"], "repair_models": dict(collections.Counter(r.get("model") for r in rr)),
            "repair_minutes": round(sum(float(r.get("minutes") or 0) for r in rr), 1), "quickfix_rounds": sum(int(q.get("rounds") or 0) for q in qf),
            "brief": brief, "licence_audit_ok": next((_load(p).get("ok") for k, p, _ in reversed(ev) if k == "license.audit"), None),
            "assets": assets_of(pid)}


def aggregate(rows: List[Dict[str, Any]], usage: Dict[str, List[dict]]) -> Dict[str, Any]:
    n = len(rows)
    k = sum(1 for r in rows if r["outcome"] == "passed")
    lo, hi = wilson(k, n)
    done = [r for r in rows if r["outcome"] in ("passed", "failed", "timeout")]
    mins = sorted(r["wall_minutes"] for r in done)
    passed_mins = sorted(r["wall_minutes"] for r in rows if r["outcome"] == "passed")

    def q(a: List[float], f: float) -> Optional[float]:
        return round(a[min(len(a) - 1, int(f * len(a)))], 1) if a else None
    calls = [u for r in rows for u in usage.get(r["pid"], [])]
    models = collections.Counter(f"{u.get('provider')}/{u.get('model')}" for u in calls)
    ok_calls = sum(1 for u in calls if u.get("ok"))
    asum = collections.Counter()
    gens = collections.Counter()
    for r in rows:
        for key in ("images", "models", "audio", "sourced", "generated", "fallback"):
            asum[key] += r["assets"].get(key, 0)
        gens.update(r["assets"].get("generators", {}))
    return {"builds": n, "passed": k, "pass_rate": round(k / n, 3) if n else None, "wilson95": [round(lo, 3), round(hi, 3)],
            "finished": len(done), "wall_minutes_median": q(mins, 0.5), "wall_minutes_p90": q(mins, 0.9), "wall_minutes_max": mins[-1] if mins else None,
            "wall_minutes_passed_median": q(passed_mins, 0.5), "wall_hours_total": round(sum(mins) / 60, 1),
            "unit_builds": sum(r["unit_builds"] for r in rows), "unit_regens": sum(r["unit_regens"] for r in rows),
            "play_gate_runs": sum(r["play_gate_runs"] for r in rows), "play_gate_failures": sum(r["play_gate_failures"] for r in rows),
            "repair_rounds": sum(r["repair_rounds"] for r in rows), "repair_minutes": round(sum(r["repair_minutes"] for r in rows), 1),
            "builds_needing_repair": sum(1 for r in rows if r["repair_rounds"]),
            "llm_calls": len(calls), "llm_ok": ok_calls, "llm_tokens": sum(int(u.get("tokens") or 0) for u in calls),
            "llm_seconds": round(sum(float(u.get("seconds") or 0) for u in calls)), "llm_models": models.most_common(25),
            "assets": dict(asum), "asset_generators": dict(gens),
            "brief_lint_failures": sum(r["brief"]["lint_fail"] for r in rows), "brief_titlefixes": sum(r["brief"]["titlefix"] for r in rows),
            "vision_ok": sum(r["brief"]["vision_ok"] for r in rows), "vision_fail": sum(r["brief"]["vision_fail"] for r in rows),
            "vision_unmeasured": sum(r["brief"]["vision_unmeasured"] for r in rows)}


def pct(x: Optional[float]) -> str:
    return "n/a" if x is None else f"{x * 100:.0f}%"


def hm(m: Optional[float]) -> str:
    return "n/a" if m is None else (f"{int(m // 60)}h {int(m % 60):02d}m" if m >= 60 else f"{m:.0f}m")


def markdown(groups: Dict[str, Dict[str, Any]], rows: List[Dict[str, Any]], audit: Dict[str, Any], title: str = "Prosper benchmark") -> str:
    L = [f"# {title}", "",
         "| Set | Builds | Passed | Pass rate | 95% interval | Median time | 90th pct | Longest | Repair rounds | Unit regens |", "|---|---|---|---|---|---|---|---|---|---|"]
    for name, g in groups.items():
        lo, hi = g["wilson95"]
        L.append(f"| {name} | {g['builds']} | {g['passed']} | {pct(g['pass_rate'])} | {pct(lo)} to {pct(hi)} | {hm(g['wall_minutes_median'])} | "
                 f"{hm(g['wall_minutes_p90'])} | {hm(g['wall_minutes_max'])} | {g['repair_rounds']} | {g['unit_regens']} |")
    if audit:
        L += ["", "## Independent audit of the finished builds", "", "Re-checked after the run, outside the pipeline's own gates (title and text lint, on-screen text, vision brief-match).", "",
              "| Set | Passed by the pipeline | Also clean in the audit | Audit flagged | Audit unmeasured |", "|---|---|---|---|---|"]
        for name in groups:
            sel = [r for r in rows if r["outcome"] == "passed" and (name == "All" or r["kind"] == name)]
            a = [audit.get(r["pid"], {}) for r in sel]
            L.append(f"| {name} | {len(sel)} | {sum(1 for x in a if x.get('ok') is True)} | {sum(1 for x in a if x.get('ok') is False)} | {sum(1 for x in a if x.get('ok') is None)} |")
    L += ["", "## Assets", "", "| Set | Images | 3D models | Audio | Sourced | Generated | Fallback |", "|---|---|---|---|---|---|---|"]
    for name, g in groups.items():
        a = g["assets"]
        L.append(f"| {name} | {a.get('images', 0)} | {a.get('models', 0)} | {a.get('audio', 0)} | {a.get('sourced', 0)} | {a.get('generated', 0)} | {a.get('fallback', 0)} |")
    gen = groups["All"]["asset_generators"]
    L += ["", "Generators used: " + (", ".join(f"{k} x{v}" for k, v in gen.items()) or "none"), "", "## Models (LLM calls attributed to the builds)", "",
          "| Provider / model | Calls |", "|---|---|"] + [f"| {m} | {c} |" for m, c in groups["All"]["llm_models"]]
    g = groups["All"]
    L += ["", f"Total: {g['llm_calls']} calls, {g['llm_ok']} answered, {g['llm_tokens']:,} tokens, {g['llm_seconds'] // 3600} h of model time.", "",
          "## Every build", "", "| # | Title | Kind | Size | Result | Time | Unit regens | Play-gate fails | Repair rounds | Images | Models | Generated |", "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in sorted(rows, key=lambda r: r["index"]):
        a = r["assets"]
        L.append(f"| {r['index'] + 1} | {r['title']} | {r['kind']} | {r['size']} | {r['outcome']}{' (' + r['why'] + ')' if r['why'] else ''} | {hm(r['wall_minutes'])} | "
                 f"{r['unit_regens']} | {r['play_gate_failures']} | {r['repair_rounds']} | {a.get('images', 0)} | {a.get('models', 0)} | {a.get('generated', 0)} |")
    return "\n".join(L) + "\n"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--specs", required=True)
    ap.add_argument("--state", required=True)
    ap.add_argument("--audit")
    ap.add_argument("--out", required=True)
    ap.add_argument("--title", default="Prosper benchmark")
    a = ap.parse_args()
    st = json.loads(Path(a.state).read_text())
    gp = Path(a.state).with_name("gaps.json")
    gaps = json.loads(gp.read_text()) if gp.is_file() else []
    rows = [build_row(i, v, gaps) for i, v in st.items()]
    usage = usage_by_build()
    audit = json.loads(Path(a.audit).read_text()) if a.audit and Path(a.audit).is_file() else {}
    groups = {"All": aggregate(rows, usage), "2D": aggregate([r for r in rows if r["kind"] == "2D"], usage),
              "3D": aggregate([r for r in rows if r["kind"] == "3D"], usage)}
    Path(a.out + ".json").write_text(json.dumps({"groups": groups, "builds": rows, "audit": audit}, indent=1))
    Path(a.out + ".md").write_text(markdown(groups, rows, audit, a.title))
    print(Path(a.out + ".md").read_text()[:3000])


if __name__ == "__main__":
    main()

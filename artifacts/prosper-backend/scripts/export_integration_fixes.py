#!/usr/bin/env python3
"""Export integration failure -> fix pairs from every build, then add the integration units of every good build.

    python scripts/export_integration_fixes.py --out /workspace/training/all

Sources, per build (every workspace on disk, each project once):
  * <project>/patch_attempts.jsonl  written by conductor/verification_wiring.py on every L1/L2 patch attempt: the files that failed, the
    verifier's error, the files after the patch, and whether they then passed. Only the integration unit is used here.
  * <project>/repairs.jsonl         Jules repairs (diff against the failing play-gate evidence) that touched integration_pass files.
  * the integration unit of every build with quality `good` (scripts/export_integration.py), so one file holds both kinds of record.

Records: type `integration_fix` (patch attempt that passed), `integration_fix_failed` (attempt that did not fix it: negative examples, quality `failed`),
`integration_repair` (Jules diff), `integration_unit` (a good build's finished unit). The prompt carries the real sibling facts (imports,
constant keys, signatures) like export_integration.py. meta.models / restricted / unknown_provenance as in export_all_builds.py; the clean split
leaves out restricted and unknown-provenance records. Writes prosper-intfix.jsonl (+ .train / .val by project, 15% val) and prosper-intfix.manifest.json.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from collections import Counter
from pathlib import Path
from typing import Dict, List, Optional

BACKEND = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND))
sys.path.insert(0, str(BACKEND / "scripts"))
import core.training_export as te  # noqa: E402
import export_all_builds as eab  # noqa: E402
import export_integration as ei  # noqa: E402

SYSTEM_FIX = ("You are Prosper's integration builder. Given a game spec, the integration unit's current files, the verifier's error and the real "
              "imports, constant keys and signatures of the sibling units, write the corrected files. Use only names that exist in the context. "
              "Output each changed file as a block with its path.")


def attempts(p) -> List[dict]:
    f = p.root / "patch_attempts.jsonl"
    out = []
    if f.is_file():
        for line in f.read_text(encoding="utf-8", errors="replace").splitlines():
            try:
                out.append(json.loads(line))
            except Exception:
                pass
    return out


def fix_records(best) -> List[dict]:
    out = []
    for _w, p, ws in best:
        ctx = None
        for a in attempts(p):
            if a.get("unit") != "integration_pass" or not a.get("after_changed"):
                continue
            if ctx is None:
                ctx = ei.context_for(p.root / "units", p.platform)
            fixed = str(a.get("verdict_after")).upper().endswith("PASS")
            cur = {k: v for k, v in (a.get("before") or {}).items() if k in a["after_changed"]}
            user = (f"{te.spec_text(p)}\n\nUnit: integration_pass\nVerifier error (L{a.get('level')}, attempt {a.get('attempt')}):\n"
                    f"{te.short(a.get('failure', ''), 3500)}\n\nCURRENT FILES:\n{te.render_files(cur)}\n\n{ctx}")
            out.append(te.rec(SYSTEM_FIX, user, te.render_files(a["after_changed"]), type="integration_fix" if fixed else "integration_fix_failed",
                              project=p.id, unit="integration_pass", genre=p.genre, platform=p.platform, level=a.get("level"), attempt=a.get("attempt"),
                              outcome="fixed" if fixed else "not_fixed", quality="good" if fixed else "failed", has_context=bool(ctx), workspace=ws))
        for r in p.repairs:
            files = [x for x in r.get("files_changed", []) if "integration_pass" in x]
            if not files or not r.get("failure_before") or not r.get("diff"):
                continue
            ok = r.get("verdict_after") == "playable"
            user = (f"{te.spec_text(p)}\n\nUnit: integration_pass\nFailure before repair:\n{te.short(r['failure_before'], 3000)}\n"
                    f"Files in play: {', '.join(files)}")
            out.append(te.rec(SYSTEM_FIX, user, te.short(r["diff"], 24_000), type="integration_repair", project=p.id, unit="integration_pass",
                              genre=p.genre, platform=p.platform, model=r.get("model"), round=r.get("round"), verdict_after=r.get("verdict_after"),
                              outcome="fixed" if ok else "not_fixed", quality="good" if ok else "failed", workspace=ws))
    return out


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--roots", nargs="+", default=eab.DEFAULT_ROOTS)
    ap.add_argument("--out", default="/workspace/training/all")
    ap.add_argument("--restrict", default=eab.DEFAULT_RESTRICT)
    ap.add_argument("--allow-unknown", action="store_true")
    ap.add_argument("--val-pct", type=int, default=15)
    args = ap.parse_args(argv)

    found, logs = eab.walk(args.roots)
    best: Dict = {}
    for ws in [w for w in found if eab.project_count(w)]:
        try:
            projs = te.load_projects(ws)
        except Exception:
            continue
        for p in projs:
            k = (p.id, hashlib.sha1(json.dumps(p.spec, sort_keys=True).encode()).hexdigest()[:12])
            w = eab.disk_weight(p)
            if k not in best or w > best[k][0]:
                best[k] = (w, p, str(ws))
    by_unit, by_build = eab.usage_map(logs)
    recs = fix_records(best.values()) + ei.project_records(best.values(), by_unit, by_build) + ei.template_records()

    scrub = te.Scrubber(te.env_secrets(BACKEND))
    restrict = re.compile(args.restrict, re.I)
    seen, kept = set(), []
    for r in recs:
        for m in r["messages"]:
            m["content"] = scrub(m["content"])
        h = hashlib.sha1(json.dumps(r["messages"], sort_keys=True).encode()).hexdigest()
        if h in seen:
            continue
        seen.add(h)
        r["meta"]["id"] = h[:16]
        r["meta"]["models"] = eab.models_for(r, by_unit, by_build)
        ms = r["meta"]["models"]
        r["meta"]["restricted"] = any(restrict.search(x) for x in ms)
        r["meta"]["unknown_provenance"] = "unknown" in ms
        kept.append(r)

    clean = lambda r: not r["meta"]["restricted"] and (args.allow_unknown or not r["meta"]["unknown_provenance"])
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    fh = {k: (out / f"prosper-intfix{s}.jsonl").open("w") for k, s in (("all", ""), ("train", ".train"), ("val", ".val"))}
    for r in kept:
        if not clean(r):
            continue
        line = json.dumps(r, ensure_ascii=False) + "\n"
        fh["all"].write(line)
        fh["val" if te.split_of(str(r["meta"]["project"]), args.val_pct) == "val" else "train"].write(line)
    for f in fh.values():
        f.close()
    tok = lambda rs: sum(len(m["content"]) for r in rs for m in r["messages"]) // 3
    cl = [r for r in kept if clean(r)]
    man = {"records_before_filter": len(kept), "records_clean": len(cl), "approx_tokens_clean": tok(cl),
           "by_type": Counter(r["meta"]["type"] for r in cl), "by_quality": Counter(r["meta"]["quality"] for r in cl),
           "by_platform": Counter(r["meta"].get("platform") for r in cl), "builds_with_patch_attempts": sum(1 for _w, p, _ in best.values() if (p.root / "patch_attempts.jsonl").is_file()),
           "excluded_restricted": sum(r["meta"]["restricted"] for r in kept),
           "excluded_unknown": sum(r["meta"]["unknown_provenance"] and not r["meta"]["restricted"] for r in kept),
           "models": dict(Counter(m for r in cl for m in r["meta"]["models"]).most_common())}
    (out / "prosper-intfix.manifest.json").write_text(json.dumps(man, indent=2, default=dict))
    print(json.dumps(man, indent=2, default=dict))
    return 0


if __name__ == "__main__":
    sys.exit(main())

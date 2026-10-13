#!/usr/bin/env python3
"""Export integration units (the unit that wires every other unit into the game) as a focused training set.

    python scripts/export_integration.py --out /workspace/training/all

Sources: integration_pass of every pipeline build that passed its play gate with a real bundle (quality `good`), and the
integration_pass part of every hand-built template. The prompt of each example is rebuilt the way the pipeline builds it,
with the real facts about the sibling units: imports, constant-map keys and class signatures (three.js) or the export catalogue
(Phaser). Without that context a model learns to invent names. The answer is the integration unit's files.

Writes prosper-int.jsonl, prosper-int.train.jsonl, prosper-int.val.jsonl (split by project, 15% val) and prosper-int.manifest.json.
Each record has meta.models (who wrote it) and meta.restricted like export_all_builds.py; the clean split leaves out restricted
and unknown-provenance records.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import sys
import tempfile
from collections import Counter
from pathlib import Path
from typing import Dict, List, Optional

BACKEND = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND))
sys.path.insert(0, str(BACKEND / "scripts"))
import core.training_export as te  # noqa: E402
import export_all_builds as eab  # noqa: E402

SYSTEM_INT = ("You are Prosper's integration builder. Given a game spec, the integration unit's brief and the real imports, "
              "constant keys and signatures of the sibling units, write the integration unit's files so the game starts and plays. "
              "Use only names that exist in the context. Output each file as a block with its path.")
IGNORE = shutil.ignore_patterns("node_modules", "asset_manifest", "web3d_play", "debug", "_stale_units", "repair", "__pycache__", ".oc",
                                "*.glb", "*.gltf", "*.png", "*.jpg", "*.jpeg", "*.webp", "*.mp3", "*.ogg", "*.wav", "*.bin", "*.min.js",
                                "main.js", "phaser-shim.js", "integration_pass")


def context_for(units_dir: Path, platform: str) -> str:
    """The sibling facts the integration unit sees in the pipeline, computed from the sibling units alone."""
    tmp = Path(tempfile.mkdtemp(prefix="int_ctx_"))
    try:
        dst = tmp / "units"
        shutil.copytree(units_dir, dst, ignore=IGNORE, symlinks=False, dirs_exist_ok=True)
        out: List[str] = []
        from conductor import ts_check as tsc
        if "three" in (platform or "").lower():
            il = tsc.import_lines(dst)
            if il:
                out.append("REAL IMPORTS (as seen from integration_pass/src/integration/main.ts; copy these lines, then call the classes and "
                           "functions they name. Any other name or path does not exist). Import and start every unit:\n" + "\n".join(il))
            cs = tsc.constants_surface(dst)
            if cs:
                out.append("CONSTANT MAPS (exact keys; any other key does not exist):\n" + "\n".join(cs))
            api = tsc.api_surface(dst)
            if api:
                out.append("SIGNATURES (constructor and public methods; call exactly these):\n" + "\n".join(api))
        else:
            try:
                from conductor import builder as bld
                fx, _ = bld._sibling_export_catalog(dst)
                if fx:
                    out.append("REAL EXPORTS OF THIS BUILD'S UNITS (import each name from the file listed; no class exists beyond those):\n"
                               + "\n".join(f"- units/{k}: {', '.join(v[:12])}" for k, v in fx.items()))
            except Exception as e:                                   # builder pulls in the whole app; lists below still work without it
                print(f"export catalogue skipped: {type(e).__name__}: {str(e)[:100]}")
        return "\n\n".join(out)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def project_records(best, by_unit, by_build) -> List[dict]:
    out = []
    for _w, p, ws in best:
        if p.quality() != "good":
            continue
        u = next((x for x in p.units if x["unit_id"] == "integration_pass" and x["state"] == "approved"), None)
        d = p.root / "units" / "integration_pass"
        if not u or not d.is_dir():
            continue
        files = te.unit_files(d)
        if not files:
            continue
        body = te.j(u["body_json"])
        ctx = context_for(p.root / "units", p.platform)
        user = (f"{te.spec_text(p)}\n\nUnit: integration_pass ({body.get('kind', 'integration')})\nSummary: {body.get('summary', '')}\n"
                f"Deliverables: {body.get('deliverables', '')}\nNotes: {body.get('notes', '')}\n\n{ctx}")
        r = te.rec(SYSTEM_INT, user, te.render_files(files), type="integration_unit", project=p.id, unit="integration_pass", genre=p.genre,
                   platform=p.platform, patch_rounds=u["patch_rounds"], outcome="approved", quality="good", files=len(files),
                   has_context=bool(ctx), workspace=ws)
        out.append(r)
    return out


def template_records() -> List[dict]:
    out = []
    root = BACKEND / "data" / "skills" / "templates"
    for pack in sorted(root.iterdir()) if root.is_dir() else []:
        d = pack / "integration_pass"
        if not d.is_dir():
            continue
        try:
            meta = json.loads((pack / "pack.json").read_text(encoding="utf-8"))
        except Exception:
            meta = {}
        files = te.unit_files(d)
        if not files:
            continue
        sk = te.read_text(pack / "SKILL.json") or ""
        try:
            desc = json.loads(sk).get("description", "")
        except Exception:
            desc = ""
        engine = meta.get("engine") or ("threejs" if "three" in pack.name else "phaser")
        ctx = context_for(pack, engine)
        user = (f"Game template: {meta.get('name', pack.name)}\nEngine: {engine}\nFamily: {meta.get('family', '')}\nSummary: {te.short(desc or meta.get('summary', ''), 1500)}\n\n"
                f"Unit: integration_pass (integration)\n\n{ctx}")
        out.append(te.rec(SYSTEM_INT, user, te.render_files(files), type="integration_unit", source="repo_pack", pack=meta.get("id", pack.name),
                          platform=engine, outcome="shipped", quality="good", files=len(files), has_context=bool(ctx),
                          project=f"template:{pack.name}"))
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
    info = [w for w in found if eab.project_count(w)]
    best: Dict = {}
    for ws in info:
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
    recs = project_records(best.values(), by_unit, by_build) + template_records()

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

    def clean(r):
        return not r["meta"]["restricted"] and (args.allow_unknown or not r["meta"]["unknown_provenance"])

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    fh = {k: (out / f"prosper-int{s}.jsonl").open("w") for k, s in (("all", ""), ("train", ".train"), ("val", ".val"))}
    for r in kept:
        if not clean(r):
            continue
        line = json.dumps(r, ensure_ascii=False) + "\n"
        fh["all"].write(line)
        fh["val" if te.split_of(str(r["meta"]["project"]), args.val_pct) == "val" else "train"].write(line)
    for f in fh.values():
        f.close()
    tok = lambda rs: sum(len(m["content"]) for r in rs for m in r["messages"]) // 3
    man = {"records_before_filter": len(kept), "records_clean": sum(clean(r) for r in kept),
           "excluded_restricted": sum(r["meta"]["restricted"] for r in kept),
           "excluded_unknown": sum(r["meta"]["unknown_provenance"] and not r["meta"]["restricted"] for r in kept),
           "approx_tokens_clean": tok([r for r in kept if clean(r)]),
           "by_source": Counter(r["meta"]["source"] for r in kept if clean(r)), "by_platform": Counter(r["meta"].get("platform") for r in kept if clean(r)),
           "with_context": sum(bool(r["meta"].get("has_context")) for r in kept if clean(r)),
           "models": dict(Counter(m for r in kept if clean(r) for m in r["meta"]["models"]).most_common())}
    (out / "prosper-int.manifest.json").write_text(json.dumps(man, indent=2, default=dict))
    print(json.dumps(man, indent=2, default=dict))
    return 0


if __name__ == "__main__":
    sys.exit(main())

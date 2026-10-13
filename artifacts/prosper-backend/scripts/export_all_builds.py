#!/usr/bin/env python3
"""Export every Prosper build found on this machine as fine-tuning data, tagged with the models that wrote it.

    python scripts/export_all_builds.py --out /workspace/training/all
    python scripts/export_all_builds.py --roots /workspace /home /tmp --out ./all --dry-run

core/training_export.py exports one workspace. This walks the disk, finds every workspace (a folder with `conductor/state.db`
that holds projects), merges them, and adds what the single-workspace export lacks:

  * Provenance. Each record gets `meta.models`, the provider/model pairs that were called for that project (and unit, for unit_build)
    according to `llm_usage*.jsonl` / `prosper_usage*.jsonl` found next to the workspaces. No usage log for a project means
    `models: ["unknown"]`.
  * Two outputs. `prosper-all.jsonl` has everything. `prosper-all.clean.jsonl` leaves out records touched by a model that matches
    --restrict (default: Claude, Gemini, GPT other than gpt-oss, Grok) and, unless --allow-unknown, records with unknown provenance.
    The default is a conservative placeholder, not legal advice: read each provider's terms and set --restrict to match.
  * The same project in several copies of the repo (worktrees, a workspace and its backup) is exported once: the copy with the most
    files on disk wins.

Writes under --out: prosper-all.jsonl, .train.jsonl, .val.jsonl (split by project), prosper-all.clean*.jsonl, manifest.json, workspaces.json.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sqlite3
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Set, Tuple

BACKEND = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND))
import core.training_export as te  # noqa: E402

DEFAULT_ROOTS = ["/workspace", "/home", "/root", "/tmp", "/opt", "/srv", "/mnt", "/data", "/var"]
DEFAULT_RESTRICT = r"claude|anthropic|gemini|(^|/)gpt-(?!oss)|grok"
PRUNE = {"node_modules", ".git", "__pycache__", ".venv", "venv", "site-packages", "proc", "sys", ".cache", ".oc"}
USAGE_NAMES = re.compile(r"^(llm_usage|prosper_usage)[^/]*\.jsonl(\.bak)?$")


def walk(roots: Iterable[str]) -> Tuple[List[Path], List[Path]]:
    """(workspace dirs, usage logs) under roots."""
    wss: Dict[str, Path] = {}
    logs: Dict[str, Path] = {}
    for root in roots:
        if not os.path.isdir(root):
            continue
        for dp, dns, fns in os.walk(root, followlinks=False):
            dns[:] = [d for d in dns if d not in PRUNE and not d.startswith("pytest-of-")]
            p = Path(dp)
            if p.name == "conductor" and "state.db" in fns:
                wss[str(p.parent)] = p.parent
            for fn in fns:
                if USAGE_NAMES.match(fn):
                    logs[str(p / fn)] = p / fn
    return sorted(wss.values()), sorted(logs.values())


def project_count(ws: Path) -> int:
    try:
        c = sqlite3.connect(f"file:{ws / 'conductor' / 'state.db'}?mode=ro", uri=True)
        try:
            return c.execute("select count(*) from projects").fetchone()[0]
        finally:
            c.close()
    except Exception:
        return 0


def disk_weight(p: te.Project) -> int:
    n = 0
    try:
        for _dp, _dn, fns in os.walk(p.root / "units"):
            n += len(fns)
    except OSError:
        pass
    return n + len(p.repairs) + (1 if p.regen else 0) + len(p.units) // 4


def usage_map(logs: List[Path]) -> Tuple[Dict[Tuple[str, str], Counter], Dict[str, Counter]]:
    """(build, unit) -> Counter of 'provider|model', and build -> Counter. Identical lines in copied logs count once."""
    by_unit: Dict[Tuple[str, str], Counter] = defaultdict(Counter)
    by_build: Dict[str, Counter] = defaultdict(Counter)
    seen: Set[str] = set()
    for f in logs:
        try:
            lines = f.read_text(errors="ignore").splitlines()
        except OSError:
            continue
        for line in lines:
            if line in seen:
                continue
            seen.add(line)
            try:
                d = json.loads(line)
            except Exception:
                continue
            b = d.get("build") or ""
            if not b or not d.get("ok", True):
                continue
            prov = re.sub(r"-\d+$", "", str(d.get("provider") or "?"))
            key = prov + "|" + str(d.get("model") or "?")
            by_unit[(b, d.get("unit") or "")][key] += 1
            by_build[b][key] += 1
    return by_unit, by_build


def models_for(r: dict, by_unit, by_build) -> List[str]:
    m = r["meta"]
    pid = str(m.get("project") or "")
    c: Counter = Counter()
    if m.get("type") == "unit_build" and (pid, m.get("unit") or "") in by_unit:
        c = by_unit[(pid, m["unit"])]
    elif pid in by_build:
        c = by_build[pid]
    out = [k.split("|", 1)[1] for k in c]
    if m.get("type") == "repair" or m.get("source") == "jules_fixes.jsonl":
        out.append("repair-agent")             # OpenCode/Jules model is not in the usage log
    if m.get("source") in ("seed_pack", "git_history", HUMAN):
        return ["human:prosper-repo"]
    return sorted(set(out)) or ["unknown"]

SYSTEM_SKILL = ("You are Prosper's template librarian. Given a template's name, engine and genre, write its SKILL.json: "
                "the description, knobs and quality notes that let the builder choose and fill it.")
SYSTEM_KIT = "You are Prosper's asset librarian. Given an asset kit's name, describe it: licence, source, tags and what it contains."
SYSTEM_SCAFFOLD = ("You are a Prosper maintainer. Given a scaffold or add-on and one of its files, write that file.")
SYSTEM_DOC = "You are Prosper's documentation writer. Given a document's path, write the document."
HUMAN = "repo_pack"


def _licence_line(d: Path) -> str:
    for n in ("LICENSE.txt", "LICENSE", "LICENCE.txt"):
        t = te.read_text(d / n)
        if t:
            return t.strip().splitlines()[0][:200]
    return ""


def repo_records(backend: Path) -> List[dict]:
    """Packs, templates, skills, asset kits, scaffolds, add-ons and docs that ship in the repo (hand-built or third-party-licensed)."""
    out: List[dict] = []
    skills = backend / "data" / "skills" / "templates"
    for pack in sorted(skills.iterdir()) if skills.is_dir() else []:
        if not pack.is_dir():
            continue
        try:
            meta = json.loads((pack / "pack.json").read_text(encoding="utf-8"))
        except Exception:
            meta = {}
        name = meta.get("name", pack.name)
        common = dict(source=HUMAN, pack=meta.get("id", pack.name), engine=meta.get("engine"), platform=meta.get("engine"),
                      family=meta.get("family"), outcome="shipped", quality="good")
        sk = te.read_text(pack / "SKILL.json")
        if sk:
            out.append(te.rec(SYSTEM_SKILL, f"Template: {name}\nEngine: {meta.get('engine', '')}\nFamily: {meta.get('family', '')}\n"
                              f"Scale: {meta.get('scale', '')}", sk, type="template_skill", **common))
        root_files = {p.name: t for p in sorted(pack.iterdir()) if p.is_file() and p.suffix.lower() in te.TEXT_EXT
                      and p.name not in te.SKIP_FILES | {"SKILL.json", "pack.json"} and (t := te.read_text(p))}
        if root_files:
            out.append(te.rec(te.SYSTEM_SEED, f"Template: {name}\nEngine: {meta.get('engine', '')}\n\nPart: (pack root)",
                              te.render_files(root_files), type="seed_part", part="_root", files=len(root_files), **common))
        for part in sorted(pack.iterdir()):
            if part.is_dir() and part.name in {"addons", "runtime"}:
                files = te.unit_files(part)
                if files:
                    out.append(te.rec(te.SYSTEM_SEED, f"Template: {name}\nEngine: {meta.get('engine', '')}\n\nPart: {part.name}",
                                      te.render_files(files), type="seed_part", part=part.name, files=len(files), **common))
    kits = backend / "data" / "asset_kits"
    for kit in sorted(kits.iterdir()) if kits.is_dir() else []:
        kj = te.read_text(kit / "kit.json")
        if not kj:
            continue
        try:
            d = json.loads(kj)
            files = d.get("files") or []
            d["files"] = sorted(set(files))[:80]
            d["file_count"] = len(set(files))
            kj = json.dumps(d, indent=1)
            lic = d.get("license", "")
        except Exception:
            lic = ""
        out.append(te.rec(SYSTEM_KIT, f"Asset kit: {kit.name}", kj + "\n\nLicence file: " + _licence_line(kit), type="asset_kit",
                          source=HUMAN, outcome="shipped", quality="good", licence=lic, platform="assets"))
    for rel, label in (("scaffolds", "scaffold"), ("addons", "addon"), ("packs/module", "pack_module"),
                       ("conductor/packs/threejs-runtime", "runtime")):
        base = backend / rel
        if not base.is_dir():
            continue
        for d in sorted(p for p in base.iterdir() if p.is_dir()) or [base]:
            files = te.unit_files(d)
            if not files:
                continue
            out.append(te.rec(SYSTEM_SCAFFOLD, f"{label}: {d.relative_to(backend)}\nFiles: {', '.join(files)}", te.render_files(files),
                              type=label, source=HUMAN, outcome="shipped", quality="good", files=len(files), platform=label))
    for md in sorted(backend.glob("Docs/*.md")) + sorted(backend.glob("**/SKILL.md")):
        if "node_modules" in md.parts:
            continue
        t = te.read_text(md)
        if t:
            out.append(te.rec(SYSTEM_DOC, f"Document: {md.relative_to(backend)}", t, type="doc", source=HUMAN, outcome="shipped",
                              quality="good", platform="docs"))
    reg = backend / "data" / "packs" / "regression.jsonl"
    try:
        for line in reg.read_text(errors="ignore").splitlines():
            d = json.loads(line)
            out.append(te.rec(SYSTEM_DIAG_PACK, f"Template {d.get('id')} version {d.get('version')} was play-tested headless. Report the verdict.",
                              f"verdict: {d.get('verdict')}\n{te.short(str(d.get('detail', '')), 3000)}", type="pack_regression", source=HUMAN,
                              outcome=str(d.get("verdict")), quality="good" if d.get("verdict") == "playable" else "failed", platform="packs"))
    except (OSError, ValueError):
        pass
    return out


SYSTEM_DIAG_PACK = "You are Prosper's template gate. Given a template and version, report the headless play-test verdict and its details."


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--roots", nargs="+", default=DEFAULT_ROOTS)
    ap.add_argument("--workspace", nargs="*", default=[], help="extra workspace dirs (each has conductor/state.db)")
    ap.add_argument("--usage", nargs="*", default=[], help="extra usage logs")
    ap.add_argument("--out", default="/workspace/training/all")
    ap.add_argument("--restrict", default=DEFAULT_RESTRICT, help="regex on model names kept out of the clean file")
    ap.add_argument("--allow-unknown", action="store_true", help="keep records with unknown provenance in the clean file")
    ap.add_argument("--no-units", action="store_true")
    ap.add_argument("--no-repo", action="store_true", help="skip packs, templates, skills, asset kits, scaffolds, add-ons and docs")
    ap.add_argument("--pii", action="store_true", help="also scrub emails, home folders and IPs")
    ap.add_argument("--dry-run", action="store_true", help="list workspaces and counts, write nothing")
    args = ap.parse_args(argv)

    found, logs = walk(args.roots)
    wss = sorted({*found, *(Path(w) for w in args.workspace)})
    logs = sorted({*logs, *(Path(u) for u in args.usage)})
    info = [{"workspace": str(w), "projects": project_count(w)} for w in wss]
    info = [i for i in info if i["projects"]]
    print(f"{len(info)} workspaces with projects, {len(logs)} usage logs")
    for i in info:
        print(f"  {i['projects']:4d}  {i['workspace']}")
    if args.dry_run:
        return 0

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "workspaces.json").write_text(json.dumps({"workspaces": info, "usage_logs": [str(x) for x in logs]}, indent=1))

    # one copy per project: same id and same spec text; the copy with most files on disk wins
    best: Dict[Tuple[str, str], Tuple[int, te.Project, str]] = {}
    for i in info:
        ws = Path(i["workspace"])
        try:
            projs = te.load_projects(ws)
        except Exception as e:
            print(f"skip {ws}: {type(e).__name__}: {e}")
            continue
        for p in projs:
            k = (p.id, hashlib.sha1(json.dumps(p.spec, sort_keys=True).encode()).hexdigest()[:12])
            w = disk_weight(p)
            if k not in best or w > best[k][0]:
                best[k] = (w, p, str(ws))
    print(f"{len(best)} distinct projects")

    records: List[dict] = []
    for _w, p, ws in best.values():
        rs: List[dict] = []
        if not args.no_units:
            rs.extend(te.unit_build_records(p))
        rs.extend(te.gate_failure_records(p))
        rs.extend(te.repair_records(p))
        rs.append(te.outcome_record(p))
        for r in rs:
            r["meta"]["workspace"] = ws
        records.extend(rs)
    for jf in sorted({*BACKEND.glob("data/jules_fixes.jsonl"), *(Path(w) / "data" / "jules_fixes.jsonl" for w in found)}):
        records.extend(te.jules_fix_records(jf))
    for root in {Path(w).parent for w in found}:
        for jf in root.glob("**/data/jules_fixes.jsonl"):
            records.extend(te.jules_fix_records(jf))
    records.extend(te.seed_pack_records(BACKEND))
    if not args.no_repo:
        records.extend(repo_records(BACKEND))
    records.extend(te.git_fix_records(BACKEND.parent.parent))

    by_unit, by_build = usage_map(logs)
    scrub = te.Scrubber(te.env_secrets(BACKEND), pii=args.pii)
    restrict = re.compile(args.restrict, re.I)
    seen: Set[str] = set()
    kept: List[dict] = []
    for r in records:
        for m in r["messages"]:
            m["content"] = scrub(m["content"])
        h = hashlib.sha1(json.dumps(r["messages"], sort_keys=True).encode()).hexdigest()
        if h in seen:
            continue
        seen.add(h)
        r["meta"]["id"] = h[:16]
        r["meta"]["models"] = models_for(r, by_unit, by_build)
        ms = r["meta"]["models"]
        r["meta"]["restricted"] = any(restrict.search(x) for x in ms)
        r["meta"]["unknown_provenance"] = "unknown" in ms or "repair-agent" in ms
        kept.append(r)

    def clean(r: dict) -> bool:
        return not r["meta"]["restricted"] and (args.allow_unknown or not r["meta"]["unknown_provenance"])

    names = {"all": "prosper-all", "clean": "prosper-all.clean"}
    handles = {}
    for tag, base in names.items():
        for sp, suf in (("all", ".jsonl"), ("train", ".train.jsonl"), ("val", ".val.jsonl")):
            handles[(tag, sp)] = (out / f"{base}{suf}").open("w")
    for r in kept:
        line = json.dumps(r, ensure_ascii=False) + "\n"
        sp = te.split_of(str(r["meta"].get("project", r["meta"]["id"])))
        for tag in ("all", "clean"):
            if tag == "clean" and not clean(r):
                continue
            handles[(tag, "all")].write(line)
            handles[(tag, sp)].write(line)
    for h in handles.values():
        h.close()

    def stats(rs: List[dict]) -> dict:
        return {"records": len(rs), "approx_tokens": sum(len(m["content"]) for r in rs for m in r["messages"]) // 4,
                "by_type": Counter(r["meta"]["type"] for r in rs), "by_quality": Counter(r["meta"].get("quality", "?") for r in rs),
                "by_platform": Counter(r["meta"].get("platform", "?") for r in rs)}
    mc: Counter = Counter()
    for r in kept:
        for x in r["meta"]["models"]:
            mc[x] += 1
    manifest = {
        "workspaces": len(info), "usage_logs": len(logs), "distinct_projects": len(best),
        "all": stats(kept), "clean": stats([r for r in kept if clean(r)]),
        "restricted_records": sum(r["meta"]["restricted"] for r in kept),
        "unknown_provenance_records": sum(r["meta"]["unknown_provenance"] for r in kept),
        "records_per_model": dict(mc.most_common()),
        "restrict_regex": args.restrict, "allow_unknown": args.allow_unknown, "redactions": scrub.count,
        "note": "Provenance comes from llm_usage logs; check each provider's terms before training on its outputs.",
    }
    (out / "manifest.json").write_text(json.dumps(manifest, indent=2, default=dict))
    print(json.dumps(manifest, indent=2, default=dict))
    return 0


if __name__ == "__main__":
    sys.exit(main())

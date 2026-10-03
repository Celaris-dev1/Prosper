"""Regression runs for packs.

``static``  (fast, no browser): manifest schema, dependency resolution, license audit, version bump, drift.
``play``    (slow): copy the pack to a scratch folder and run the real play gate on it (the same merge + headless
            browser gate a build faces: ``scripts/repair_check.check``). A pass records the content hash and the
            pipeline commit on the pack (``verified``); a failure is logged and the pack's level is not raised.

Every run appends a line to ``data/packs/regression.jsonl``; ``history()`` reads it back.
Known, tracked problems live in ``known_issues.json`` so CI stays green while they stay visible; a known issue
that no longer reproduces must be removed from the file (the static test enforces both directions).
"""
from __future__ import annotations

import json
import os
import shutil
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any, Dict, List, Optional

from . import licenses, manifest as mf, registry

KNOWN = Path(__file__).with_name("known_issues.json")


def log_path() -> Path:
    data = os.getenv("PROSPER_DATA_DIR") or str(registry.BACKEND / "data")
    return Path(data) / "packs" / "regression.jsonl"


def known_issues() -> Dict[str, List[str]]:
    try:
        return json.loads(KNOWN.read_text(encoding="utf-8"))
    except Exception:
        return {}


def static(ids: Optional[List[str]] = None) -> Dict[str, Any]:
    """{"problems": {id: [...]}, "new": {id: [...]}, "stale_known": {id: [...]}, "known": {id: [...]}}.

    ``new`` is what CI fails on: problems not in known_issues.json. ``stale_known`` lists known issues that
    no longer occur (remove them)."""
    probs = registry.validate_all()
    if ids:
        probs = {k: v for k, v in probs.items() if k in ids}
    known = known_issues()
    new: Dict[str, List[str]] = {}
    seen_known: Dict[str, List[str]] = {}
    for pid, ps in probs.items():
        for p in ps:
            (seen_known if any(k in p for k in known.get(pid, [])) else new).setdefault(pid, []).append(p)
    stale: Dict[str, List[str]] = {}
    for pid, ks in known.items():
        if ids and pid not in ids:
            continue
        for k in ks:
            if not any(k in p for p in probs.get(pid, [])):
                stale.setdefault(pid, []).append(k)
    return {"problems": probs, "new": new, "stale_known": stale, "known": seen_known}


def static_node(ids: Optional[List[str]] = None) -> Dict[str, List[str]]:
    """Export every Node service pack (with its dependencies) to a scratch folder and lint it. Needs
    PROSPER_PACK_SOURCES pointing at a source repo. {pack id: problems}."""
    from . import node_lint
    packs = registry.primary(registry.discover())
    out: Dict[str, List[str]] = {}
    for pid, m in sorted(packs.items()):
        if m.get("kind") != "service" or (ids and pid not in ids):
            continue
        scratch = Path(tempfile.mkdtemp(prefix="pack_lint_"))
        try:
            registry.export(pid, scratch)
            probs = [p for ps in node_lint.check_export(scratch).values() for p in ps]
        except Exception as e:
            probs = [f"export failed: {e}"]
        finally:
            shutil.rmtree(scratch, ignore_errors=True)
        if probs:
            out[pid] = probs
    return out


def _gate(content: Path, m: Dict[str, Any], scratch: Path) -> Dict[str, Any]:
    """Run the real gate for a pack's engine on a scratch copy."""
    units = scratch / "units"
    shutil.copytree(content, units, ignore=shutil.ignore_patterns("node_modules", "__pycache__", ".git", "pack.json"))
    import importlib.util
    spec = importlib.util.spec_from_file_location("prosper_repair_check", registry.BACKEND / "scripts" / "repair_check.py")
    rc = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(rc)   # type: ignore[union-attr]
    engine = m.get("engine")
    if engine == "godot":
        return rc.check_godot(units, "3d")
    platform = "threejs" if engine == "threejs" else "phaser+js"
    v = rc.check(units, platform, (m.get("family") or "").split(":")[-1], pid="regress-" + m["id"])
    if engine in ("threejs", "phaser") and v.get("verdict") == "playable":
        from . import baselines
        frames = v.get("frames") if engine == "threejs" else baselines.capture_phaser(units)
        if os.getenv("PROSPER_UPDATE_BASELINES") == "1" or not baselines.path(m["id"]).is_file():
            baselines.record(m["id"], frames)                          # the first passing run (or an explicit re-record) sets the baseline
        else:
            cmp = baselines.compare(m["id"], frames)
            v["baseline"] = cmp
            if cmp["status"] == "changed":
                return {**v, "verdict": "look-changed", "detail": cmp["detail"]}
    return v


def play(pid: str, entries: Optional[Dict[str, List[registry.Entry]]] = None, gate=None) -> Dict[str, Any]:
    """Run the play gate on one pack. ``gate`` is injectable for tests: gate(content, manifest, scratch) -> verdict dict."""
    entries = entries or registry.discover()
    if pid not in entries:
        return {"id": pid, "verdict": "missing", "detail": "no such pack"}
    e = entries[pid][0]
    m = registry.refresh(e, bump=False)
    if m.get("kind") != "template":
        return {"id": pid, "verdict": "skipped", "detail": f"{m.get('kind')} packs are exercised through the templates that use them"}
    t0 = time.time()
    errors: List[str] = []
    scratch = Path(tempfile.mkdtemp(prefix="pack_regress_"))
    try:
        v = (gate or _gate)(e.content, m, scratch)
        verdict, detail = v.get("verdict", "not-run"), str(v.get("detail", ""))
        errors = [str(e)[:300] for e in (v.get("console_errors_detail") or v.get("console_errors") or [])[:8]] \
            if isinstance(v.get("console_errors_detail") or v.get("console_errors") or [], list) else []
    except Exception as ex:                               # a crashing harness is a failure, not a pass
        verdict, detail, errors = "harness-error", f"{type(ex).__name__}: {ex}", []
    finally:
        shutil.rmtree(scratch, ignore_errors=True)
    res = {"id": pid, "version": m["version"], "hash": m["content"]["hash"], "verdict": verdict,
           "detail": detail[:1500], "errors": errors, "seconds": round(time.time() - t0, 1), "pipeline": registry.pipeline_sha(),
           "at": int(time.time())}
    record(res)
    for en in entries[pid]:                               # keep the failure on the manifest too, so `packs list` shows it
        if not (en.dir / mf.MANIFEST).is_file():
            continue
        cur = mf.read(en.dir)
        if verdict == "playable":
            cur.pop("failing", None)
        else:
            cur["failing"] = {"verdict": verdict, "at": res["at"], "hash": res["hash"], "detail": detail[:200]}
        mf.write(en.dir, cur)
    if verdict == "playable":
        for en in entries[pid]:                           # seed and its installed copy carry the same record
            cur = mf.read(en.dir) if (en.dir / mf.MANIFEST).is_file() else registry.refresh(en, bump=False)
            v0 = cur.get("verified") or {}
            level = v0.get("level", "none")
            cur["verified"] = {"level": "gated" if level in ("none", "") else level, "gate": "play", "at": res["at"],
                               "pipeline": res["pipeline"], "hash": res["hash"]}
            cur["content"] = m["content"]
            mf.write(en.dir, cur)
    return res


def record(res: Dict[str, Any]) -> None:
    p = log_path()
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(res) + "\n")


def history(pid: Optional[str] = None) -> List[Dict[str, Any]]:
    p = log_path()
    if not p.is_file():
        return []
    rows = [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()]
    return [r for r in rows if not pid or r["id"] == pid]


def play_all(ids: Optional[List[str]] = None, engine: Optional[str] = None, jobs: int = 1, gate=None) -> List[Dict[str, Any]]:
    entries = registry.discover()
    packs = registry.primary(entries)
    todo = [i for i in sorted(packs) if packs[i]["kind"] == "template" and (not ids or i in ids)
            and (not engine or packs[i]["engine"] == engine)]
    if jobs <= 1:
        return [play(i, entries, gate) for i in todo]
    with ThreadPoolExecutor(max_workers=jobs) as ex:
        return list(ex.map(lambda i: play(i, entries, gate), todo))

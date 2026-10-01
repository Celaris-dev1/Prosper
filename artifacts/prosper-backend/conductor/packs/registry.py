"""Pack registry: find every pack on disk, synthesize manifests for the ones that predate ``pack.json``,
keep versions honest (content changed -> version bumped), and resolve dependencies.

Where packs live (each directory holding a ``pack.json``):

    conductor/skill_seeds/<slot>/            hand-perfected templates (content under units/)   source of truth
    data/skills/templates/<slot>/            installed + build-crystallized templates
    conductor/addons/<family>/<id>/          Phaser add-ons;   conductor/addons/runtime/  the add-on host
    packs/<kind>/<name>/                     Celaris-derived and external packs (services, engine modules, assets)
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional

from . import licenses, manifest as mf

BACKEND = Path(__file__).resolve().parent.parent.parent
SEEDS = BACKEND / "conductor" / "skill_seeds"
ADDONS = BACKEND / "conductor" / "addons"
PACKS = BACKEND / "packs"
HOST_ID = "phaser.addon-host"
OWN_CODE_LICENSE = "LicenseRef-Proprietary"


def templates_dir() -> Path:
    override = os.getenv("PROSPER_SKILL_TEMPLATES_DIR")
    if override:
        return Path(override)
    data = os.getenv("PROSPER_DATA_DIR") or str(BACKEND / "data")
    return Path(data) / "skills" / "templates"


@dataclass
class Entry:
    manifest: Dict[str, Any]
    dir: Path                       # where pack.json lives
    content: Path                   # the tree that is hashed / shipped
    origin: str                     # seed | installed | addon | packs
    problems: List[str] = field(default_factory=list)

    @property
    def id(self) -> str:
        return self.manifest["id"]


def pipeline_sha() -> str:
    try:
        return subprocess.run(["git", "-C", str(BACKEND), "rev-parse", "--short", "HEAD"], capture_output=True,
                              text=True, timeout=10).stdout.strip()
    except Exception:
        return ""


def _slug(s: str) -> str:
    return re.sub(r"[^a-z0-9_-]+", "-", (s or "").lower()).strip("-") or "unknown"


# ── synthesizing manifests for packs that have none ───────────────────────

def _family(engine: str, genre: str, desc: str) -> str:
    from conductor import game_families as gf
    if engine in ("threejs", "godot", "roblox"):
        return "3d:" + gf.family_of_3d(genre, desc)
    return gf.family_of(genre, desc)


def synth_template(meta: Dict[str, Any], slot: str, source: str) -> Dict[str, Any]:
    engine = mf.new_manifest()["engine"]
    plat = _slug(meta.get("platform", "phaser").split("+")[0])
    engine = plat if plat in mf.ENGINES else "any"
    genre, scale = _slug(meta.get("genre", "")), meta.get("scale", "small")
    score = float(meta.get("quality_score") or 0)
    seed = meta.get("source") == "seed" or "seed_version" in meta
    level = "perfected" if (seed and score >= 10) else ("gated" if score >= 8 else "none")
    return mf.new_manifest(
        id=f"{plat}.{genre}.{scale}", name=meta.get("name") or meta.get("title") or slot, kind="template",
        version="1.0.0" if not meta.get("seed_version") else f"1.{int(meta['seed_version']) - 1}.0",
        engine=engine, family=_family(engine, genre, meta.get("description", "")), scale=scale,
        summary=(meta.get("description") or "")[:300],
        requires=[{"id": HOST_ID, "range": "^1.0.0"}] if engine == "phaser" else [],
        verified={"level": level, "gate": "legacy" if level != "none" else "", "at": 0, "pipeline": "", "hash": ""},
        source={"origin": "seed" if seed else "build", "ref": meta.get("project_id") or slot},
        license={"code": OWN_CODE_LICENSE, "assets": []},
    )


def _numeric_knobs(options: Dict[str, Any]) -> List[Dict[str, Any]]:
    out = []
    for k, v in (options or {}).get("default", {}).items():
        name = re.sub(r"([A-Z])", lambda m: "_" + m.group(1).lower(), k)
        if isinstance(v, bool):
            out.append({"name": name, "type": "bool", "default": v, "key": k})
        elif isinstance(v, int):
            out.append({"name": name, "type": "int", "default": v, "min": 0, "key": k})
        elif isinstance(v, float):
            out.append({"name": name, "type": "float", "default": v, "min": 0, "key": k})
        else:
            out.append({"name": name, "type": "string", "default": str(v), "key": k})
    return out


def synth_addon(family: str, d: Path) -> Dict[str, Any]:
    meta = json.loads((d / "addon.json").read_text(encoding="utf-8"))
    from conductor.addons import ts_needs_of
    needs = ts_needs_of(d / "index.ts")
    if needs is None:
        needs = meta.get("needs", [])
    return mf.new_manifest(
        id=f"phaser.{_slug(family)}.{_slug(meta.get('id') or d.name)}", name=meta.get("title") or d.name,
        kind="addon", engine="phaser", family=family, scale="", summary=(meta.get("summary") or "")[:300],
        requires=[{"id": HOST_ID, "range": "^1.0.0"}], needs=sorted(set(needs)),
        knobs=_numeric_knobs(meta.get("options") or {}),
        verified={"level": "gated", "gate": "legacy", "at": 0, "pipeline": "", "hash": ""},
        source={"origin": "seed", "ref": f"addons/{family}/{d.name}"},
        license={"code": OWN_CODE_LICENSE, "assets": []},
    )


def synth_host() -> Dict[str, Any]:
    return mf.new_manifest(
        id=HOST_ID, name="Phaser add-on host (AddonHost + AddonRunner)", kind="addon", engine="phaser",
        summary="Runtime that installs add-ons into a generated GameScene and brokers capabilities and events.",
        provides=["host.cap", "host.on", "host.provide", "host.emit"],
        verified={"level": "gated", "gate": "legacy", "at": 0, "pipeline": "", "hash": ""},
        source={"origin": "seed", "ref": "addons/runtime"}, license={"code": OWN_CODE_LICENSE, "assets": []})


# ── discovery ─────────────────────────────────────────────────────────────

def _scan_roots() -> Iterable[tuple]:
    """(pack dir, content root, origin, synth callable | None)."""
    if SEEDS.is_dir():
        for d in sorted(SEEDS.iterdir()):
            if (d / "SKILL.json").is_file() and (d / "units").is_dir():
                meta = json.loads((d / "SKILL.json").read_text(encoding="utf-8"))
                yield d, d / "units", "seed", (lambda m=meta, s=d.name: synth_template(m, s, "seed"))
    t = templates_dir()
    if t.is_dir():
        for d in sorted(t.iterdir()):
            if d.name.startswith(".") or not (d / "SKILL.json").is_file():
                continue
            meta = json.loads((d / "SKILL.json").read_text(encoding="utf-8"))
            yield d, d, "installed", (lambda m=meta, s=d.name: synth_template(m, s, "build"))
    rt = ADDONS / "runtime"
    if rt.is_dir():
        yield rt, rt, "addon", synth_host
    if ADDONS.is_dir():
        for fam in sorted(ADDONS.iterdir()):
            if not fam.is_dir() or fam.name in ("runtime", "__pycache__"):
                continue
            for d in sorted(fam.iterdir()):
                if (d / "addon.json").is_file() and (d / "index.ts").is_file():
                    yield d, d, "addon", (lambda f=fam.name, p=d: synth_addon(f, p))
    if PACKS.is_dir():
        for kind in sorted(PACKS.iterdir()):
            if not kind.is_dir():
                continue
            for d in sorted(kind.iterdir()):
                if (d / mf.MANIFEST).is_file():
                    yield d, d, "packs", None


def discover(synthesize: bool = True) -> Dict[str, List[Entry]]:
    """{pack id: [Entry, ...]}. A seed and its installed copy share an id; the seed is listed first."""
    found: Dict[str, List[Entry]] = {}
    for d, content, origin, synth in _scan_roots():
        try:
            if (d / mf.MANIFEST).is_file():
                m = mf.read(d)
            elif synthesize and synth:
                m = synth()
            else:
                continue
        except Exception as e:
            found.setdefault(f"?{d}", []).append(Entry({"id": f"?{d.name}"}, d, content, origin, [f"unreadable: {e}"]))
            continue
        found.setdefault(m["id"], []).append(Entry(m, d, content, origin))
    return found


def primary(entries: Dict[str, List[Entry]]) -> Dict[str, Dict[str, Any]]:
    return {pid: es[0].manifest for pid, es in entries.items() if not pid.startswith("?")}


# ── refreshing manifests ──────────────────────────────────────────────────

def refresh(e: Entry, bump: bool = True, pipeline: Optional[str] = None) -> Dict[str, Any]:
    """Recompute content hash, license record and version for one pack. Returns the updated manifest."""
    m = dict(e.manifest)
    ch = mf.content_hash(e.content)
    old = (m.get("content") or {}).get("hash", "")
    if old and old != ch["hash"] and bump:
        m["version"] = mf.bump(m["version"], "patch")
    m["content"] = ch
    if m.get("kind") in ("template", "asset", "skill", "service", "addon"):
        s = licenses.scan(e.content)
        m["license"] = {"code": (m.get("license") or {}).get("code") or OWN_CODE_LICENSE,
                        "assets": s["licenses"], "uncovered": len(s["uncovered"])}
    v = dict(m.get("verified") or {})
    if v.get("hash") and v["hash"] != ch["hash"]:
        v["level"] = "none" if v.get("gate") != "legacy" else v["level"]
    m["verified"] = v
    return m


def migrate(write: bool = True) -> List[str]:
    """Write pack.json for every pack that lacks one and refresh the others. Idempotent. Returns change lines."""
    lines: List[str] = []
    for pid, es in sorted(discover().items()):
        for e in es:
            if pid.startswith("?"):
                continue
            had = (e.dir / mf.MANIFEST).is_file()
            seed = next((x for x in es if x.origin == "seed"), None)
            # an installed copy of a seed carries the seed's manifest verbatim (it is the seed's deployment)
            m = refresh(seed) if (seed and e.origin == "installed") else refresh(e)
            if (e.dir / mf.MANIFEST).is_file() and mf.read(e.dir) == m:
                continue
            lines.append(f"{'update' if had else 'create'} {e.origin:9s} {pid} v{m['version']}  {e.dir}")
            if write:
                mf.write(e.dir, m)
    return lines


def validate_all() -> Dict[str, List[str]]:
    """{pack id: problems} for every pack: manifest schema, dependency resolution, licenses, drift."""
    entries = discover()
    packs = primary(entries)
    out: Dict[str, List[str]] = {}
    for pid, es in entries.items():
        probs: List[str] = []
        for e in es:
            probs += [f"{p}" for p in e.problems]
            if pid.startswith("?"):
                continue
            probs += mf.validate(e.manifest)
            if (e.dir / mf.MANIFEST).is_file() and mf.drifted(e.manifest, e.content):
                probs.append(f"drifted: content changed since it was verified ({e.origin} copy at {e.dir})")
            if (e.dir / mf.MANIFEST).is_file():
                ch = mf.content_hash(e.content)["hash"]
                if (e.manifest.get("content") or {}).get("hash") not in ("", ch):
                    probs.append(f"version not bumped: content changed but still v{e.manifest['version']} ({e.origin})")
        if not pid.startswith("?"):
            a = licenses.audit(es[0].content, "commercial", (es[0].manifest.get("license") or {}).get("assets"))
            probs += [f"license: {b['license']} - {b['reason']}" for b in a["blocked"]]
            probs += mf.resolve(pid, packs)["problems"]
            seed = next((x for x in es if x.origin == "seed"), None)
            for e in es:
                if seed and e.origin == "installed" and (e.dir / mf.MANIFEST).is_file() \
                        and e.manifest.get("version") != seed.manifest.get("version"):
                    probs.append(f"installed copy is v{e.manifest.get('version')}, seed is v{seed.manifest.get('version')}: reinstall the seed")
        if probs:
            out[pid] = sorted(set(probs))
    return out

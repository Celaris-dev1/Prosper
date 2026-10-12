"""Pack registry: find every pack on disk, synthesize manifests for the ones that predate ``pack.json``,
keep versions honest (content changed -> version bumped), and resolve dependencies.

Where packs live (each directory holding a ``pack.json``):

    conductor/skill_seeds/<slot>/            hand-perfected templates (content under units/)   source of truth
    data/skills/templates/<slot>/            installed + build-crystallized templates
    conductor/addons/<family>/<id>/          Phaser add-ons;   conductor/addons/runtime/  the add-on host
    packs/<kind>/<name>/                     Celaris-derived and external packs (services, engine modules, assets)
    <user_packs>/<kind>/<slug>/              packs the user uploaded (conductor/packs/user_packs.py)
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
_DEFAULT_SEEDS = SEEDS
from core.protected_assets import seeds_dir


def _seeds() -> Path:
    """The seeds folder: an override of SEEDS (tests) wins; otherwise ask the protected-assets layer, which unpacks the licensed pack in a release."""
    return SEEDS if SEEDS != _DEFAULT_SEEDS else seeds_dir()
ADDONS = BACKEND / "conductor" / "addons"
PACKS = BACKEND / "packs"
HOST_ID = "phaser.addon-host"
HOST_ID_3D = "threejs.addon-host"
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
    origin: str                     # seed | installed | addon | packs | user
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


def _template_requires(engine: str, meta: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Phaser templates need the Phaser add-on host. A three.js seed composed with add-ons (SKILL.json ``addon_packs``) needs the runtime,
    the three.js host and each add-on pack."""
    if engine == "phaser":
        return [{"id": HOST_ID, "range": "^1.0.0"}]
    if engine == "threejs" and meta.get("addon_packs"):
        return [{"id": RUNTIME_ID, "range": "^1.0.0"}, {"id": HOST_ID_3D, "range": "^1.0.0"}] + [{"id": i, "range": "^1.0.0"} for i in meta["addon_packs"]]
    return []


def _template_knobs(meta: Dict[str, Any]) -> List[Dict[str, Any]]:
    """A composed seed has the same knobs as the small seed it was composed from (SKILL.json ``knobs_from``)."""
    src = meta.get("knobs_from")
    pj = _seeds() / src / "pack.json" if src else None
    return json.loads(pj.read_text(encoding="utf-8")).get("knobs", []) if pj and pj.is_file() else []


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
        requires=_template_requires(engine, meta), knobs=_template_knobs(meta),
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
    from conductor.addons import entry_of, is_3d, ts_needs_of
    entry = entry_of(d)
    needs = ts_needs_of(entry) if entry else None
    if needs is None:
        needs = meta.get("needs", [])
    three = is_3d(d)
    engine = "threejs" if three else "phaser"
    return mf.new_manifest(
        id=f"{engine}.{_slug(family)}.{_slug(meta.get('id') or d.name)}", name=meta.get("title") or d.name,
        kind="addon", engine=engine, family=("3d:" + family) if three else family, scale="", summary=(meta.get("summary") or "")[:300],
        requires=[{"id": HOST_ID_3D if three else HOST_ID, "range": "^1.0.0"}], needs=sorted(set(needs)),
        knobs=_numeric_knobs(meta.get("options") or {}),
        verified={"level": "gated", "gate": "legacy", "at": 0, "pipeline": "", "hash": ""},
        source={"origin": "seed", "ref": f"addons/{family}/{d.name}"},
        license={"code": OWN_CODE_LICENSE, "assets": []},
    )


def synth_host_3d() -> Dict[str, Any]:
    return mf.new_manifest(
        id=HOST_ID_3D, name="three.js add-on host (AddonHost + AddonRunner)", kind="addon", engine="threejs",
        summary="Runtime that installs add-ons into a three.js template and brokers capabilities and events (same contract as the Phaser host).",
        provides=["host.cap", "host.on", "host.provide", "host.emit"],
        verified={"level": "gated", "gate": "legacy", "at": 0, "pipeline": "", "hash": ""},
        source={"origin": "seed", "ref": "addons/runtime3d"}, license={"code": OWN_CODE_LICENSE, "assets": []})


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
    if _seeds().is_dir():
        for d in sorted(_seeds().iterdir()):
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
    rt3 = ADDONS / "runtime3d"
    if rt3.is_dir():
        yield rt3, rt3, "addon", synth_host_3d
    if ADDONS.is_dir():
        for fam in sorted(ADDONS.iterdir()):
            if not fam.is_dir() or fam.name in ("runtime", "runtime3d", "__pycache__"):
                continue
            for d in sorted(fam.iterdir()):
                if (d / "addon.json").is_file() and ((d / "index.ts").is_file() or (d / "index.js").is_file()):
                    yield d, d, "addon", (lambda f=fam.name, p=d: synth_addon(f, p))
    for src in (x for x in os.environ.get("PROSPER_PACK_SOURCES", "").split(os.pathsep) if x):
        pk = Path(src) / "packs"                     # a source repo (Celaris): <repo>/packs/<name>/pack.json
        if pk.is_dir():
            for d in sorted(pk.iterdir()):
                if (d / mf.MANIFEST).is_file():
                    yield d, Path(src), "source", None
    try:
        from . import user_packs
        ur = user_packs.user_root()
    except Exception:
        ur = None
    if ur is not None and ur.is_dir():                       # packs the user uploaded: <user_packs>/<kind>/<slug>/pack.json
        for kind in sorted(ur.iterdir()):
            if not kind.is_dir():
                continue
            for d in sorted(kind.iterdir()):
                if not d.name.startswith(".") and (d / mf.MANIFEST).is_file():
                    yield d, d, "user", None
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

def hash_of(e: Entry) -> Dict[str, Any]:
    paths = (e.manifest.get("service") or {}).get("paths")
    return mf.content_hash_paths(e.content, paths) if (e.origin == "source" and paths) else mf.content_hash(e.content)


def refresh(e: Entry, bump: bool = True, pipeline: Optional[str] = None) -> Dict[str, Any]:
    """Recompute content hash, license record and version for one pack. Returns the updated manifest."""
    m = dict(e.manifest)
    ch = hash_of(e)
    old = (m.get("content") or {}).get("hash", "")
    if old and old != ch["hash"] and bump:
        m["version"] = mf.bump(m["version"], "patch")
    m["content"] = ch
    if m.get("kind") in ("template", "asset", "skill", "addon") or (m.get("kind") in ("service", "module") and e.origin != "source"):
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


def knob_config_problems(e: Entry) -> List[str]:
    """A template's asset_manifest/config.json and its declared knobs must agree: every config key has a knob, every
    knob default equals the config value, and every config value is legal for its knob."""
    cfg_path = e.content / "asset_manifest" / "config.json"
    knobs = (e.manifest.get("knobs") or [])
    if e.manifest.get("kind") != "template" or not knobs or not cfg_path.is_file():
        return []
    try:
        cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
    except Exception as ex:
        return [f"asset_manifest/config.json unreadable: {ex}"]
    by_key = {k.get("key") or k["name"]: k for k in knobs}
    out = []
    for key, val in cfg.items():
        if key == "id":
            continue
        k = by_key.get(key)
        if not k:
            out.append(f"config.json key {key!r} has no declared knob")
        elif k.get("default") != val:
            out.append(f"knob {k['name']!r} default {k.get('default')!r} differs from config.json {val!r}")
        else:
            out += [f"config.json {key}: {p}" for p in mf.knob_value_problems(k, val)]
    for key in by_key:
        if key not in cfg:
            out.append(f"knob {by_key[key]['name']!r} is not in config.json")
    return out


def validate_all() -> Dict[str, List[str]]:
    """{pack id: problems} for every pack: manifest schema, dependency resolution, licenses, drift."""
    entries = discover()
    packs = primary(entries)
    out: Dict[str, List[str]] = {}
    stale = stale_vendored(entries)
    for pid, es in entries.items():
        probs: List[str] = list(stale.get(pid, []))
        for e in es:
            probs += [f"{p}" for p in e.problems]
            if pid.startswith("?"):
                continue
            probs += mf.validate(e.manifest)
            probs += knob_config_problems(e)
            if (e.dir / mf.MANIFEST).is_file() and (e.manifest.get("verified") or {}).get("hash") \
                    and e.manifest["verified"]["hash"] != hash_of(e)["hash"]:
                probs.append(f"drifted: content changed since it was verified ({e.origin} copy at {e.dir})")
            sg = e.manifest.get("signature") if (e.dir / mf.MANIFEST).is_file() else None
            if sg and sg.get("signed_hash") != hash_of(e)["hash"]:
                probs.append(f"signature is stale: the content changed after it was signed, re-sign it ({e.origin} copy at {e.dir})")
            if (e.dir / mf.MANIFEST).is_file():
                ch = hash_of(e)["hash"]
                if (e.manifest.get("content") or {}).get("hash") not in ("", ch):
                    probs.append(f"version not bumped: content changed but still v{e.manifest['version']} ({e.origin})")
        if not pid.startswith("?"):
            if es[0].origin != "source":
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


def export(pid: str, out: Path, with_deps: bool = True) -> Dict[str, Any]:
    """Copy a pack (and its required packs, dependencies first) into ``out`` keeping relative paths, and write
    ``PACKS.lock.json`` (id, version, content hash per pack) and ``PACKS.md`` (ports, env, databases, how to run)."""
    import shutil
    entries = discover()
    packs = primary(entries)
    r = mf.resolve(pid, packs) if with_deps else {"order": [pid], "problems": []}
    if r["problems"]:
        raise ValueError("; ".join(r["problems"]))
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    lock, notes = [], []
    for i in r["order"]:
        e = entries[i][0]
        m = e.manifest
        paths = (m.get("service") or {}).get("paths")
        if e.origin == "source" and paths:
            for rel in paths:
                src = e.content / rel
                dst = out / rel
                if src.is_dir():
                    shutil.copytree(src, dst, dirs_exist_ok=True, ignore=shutil.ignore_patterns("node_modules", "package-lock.json", "__pycache__", ".godot"))
                elif src.is_file():
                    dst.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copyfile(src, dst)
        else:
            shutil.copytree(e.content, out / i.replace(".", "/"), dirs_exist_ok=True,
                            ignore=shutil.ignore_patterns("node_modules", "__pycache__", ".git", "pack.json"))
        lock.append({"id": i, "version": m["version"], "hash": hash_of(e)["hash"], "kind": m["kind"], "license": m.get("license", {})})
        sv = m.get("service") or {}
        notes.append(f"## {m['name']} (`{i}` v{m['version']})\n{m.get('summary', '')}\n"
                     + (f"- ports: {', '.join(sv['ports'])}\n" if sv.get("ports") else "")
                     + (f"- databases: {', '.join(sv['db'])}\n" if sv.get("db") else "")
                     + (f"- env: {', '.join(sv['env'])}\n" if sv.get("env") else ""))
    (out / "PACKS.lock.json").write_text(json.dumps({"root": pid, "packs": lock}, indent=2) + "\n", encoding="utf-8")
    (out / "PACKS.md").write_text(f"# {pid}\n\nInstalled packs, dependencies first:\n\n" + "\n".join(notes), encoding="utf-8")
    return {"order": r["order"], "out": str(out), "files": sum(1 for _ in out.rglob("*") if _.is_file())}


RUNTIME_ID = "threejs.runtime"


def vendor(template_id: str, runtime_id: str = RUNTIME_ID) -> Dict[str, Any]:
    """Copy a module pack's ``src/`` into a template as ``runtime/`` and record the hash it was copied at
    (``vendored`` in the template's manifest). validate_all() reports a template whose copy no longer matches the pack."""
    import shutil
    entries = discover()
    if template_id not in entries or runtime_id not in entries:
        raise KeyError(f"unknown pack: {template_id if template_id not in entries else runtime_id}")
    src = entries[runtime_id][0].content / "src"
    h = mf.content_hash(src)["hash"]
    done = []
    for e in entries[template_id]:
        if e.origin == "installed" and any(x.origin == "seed" for x in entries[template_id]):
            continue                                    # the installer re-copies the seed
        dst = e.content / "runtime"
        shutil.rmtree(dst, ignore_errors=True)
        shutil.copytree(src, dst, ignore=shutil.ignore_patterns("__pycache__"))
        m = mf.read(e.dir) if (e.dir / mf.MANIFEST).is_file() else dict(e.manifest)
        m["vendored"] = {**(m.get("vendored") or {}), runtime_id: h}
        if not any(r["id"] == runtime_id for r in m.get("requires", [])):
            m["requires"] = list(m.get("requires", [])) + [{"id": runtime_id, "range": "^1.0.0"}]
        mf.write(e.dir, m)
        done.append(str(e.dir))
    return {"hash": h, "vendored_into": done}


def stale_vendored(entries: Dict[str, List[Entry]]) -> Dict[str, List[str]]:
    out: Dict[str, List[str]] = {}
    for pid, es in entries.items():
        for e in es:
            for rid, h in ((e.manifest.get("vendored") or {}).items()):
                if rid not in entries:
                    out.setdefault(pid, []).append(f"vendored {rid} is not an installed pack")
                    continue
                cur = mf.content_hash(entries[rid][0].content / "src")["hash"]
                have = mf.content_hash(e.content / "runtime")["hash"] if (e.content / "runtime").is_dir() else ""
                if have != cur:
                    out.setdefault(pid, []).append(f"vendored {rid} is stale ({e.origin} copy): run `python -m conductor.packs vendor {pid}`")
    return out

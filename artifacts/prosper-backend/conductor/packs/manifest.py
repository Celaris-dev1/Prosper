"""Pack manifest: schema, semver, content hash, validation, dependency resolution.

``pack.json`` fields (schema 1)::

    id         "phaser.shooter.small"         unique, dot-separated lowercase [a-z0-9_-]
    name       human title
    kind       template | addon | asset | skill | service | module   (module = engine/UI code library)
    version    semver "1.2.0"
    engine     phaser | threejs | godot | roblox | node | any
    family     core-loop family ("top_down_action", "3d:arena_3d", ...) or ""
    scale      small | medium | large | ""    (templates)
    summary    one sentence
    requires   [{"id": "...", "range": "^1.0.0"}]       other packs this one needs
    provides   ["capability", ...]                        capabilities other packs may need
    needs      ["capability", ...]                        capabilities the host must provide
    license    {"code": "SPDX", "assets": ["SPDX", ...]}  filled by the licensing engine
    verified   {"level": "none|gated|perfected", "gate": "play|smoke|static", "at": epoch,
                "pipeline": "<git sha>", "hash": "<content hash it was verified at>"}
    knobs      [{"name", "type": "string|int|float|bool|choice", "default", "choices", "min", "max", "doc"}]
    recommends [{"id": "...", "range": "^1.0.0"}]       optional companions (a gateway routes to services it does not need)
    service    {"ports": [..], "env": [..], "db": [..], "paths": [..], "endpoints": N}   node services / source packs
    source     {"origin": "seed|build|celaris|external", "ref": "..."}
    content    {"hash": "<sha256 of the pack's files>", "files": N, "bytes": N}

Versioning: a change to a pack's content bumps its version (patch by default). ``verified.hash`` records the
content the gate last passed; a pack whose content hash differs from it is *drifted* and must be re-verified.
"""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Tuple

SCHEMA = 1
KINDS = ("template", "addon", "asset", "skill", "service", "module")
ENGINES = ("phaser", "threejs", "godot", "roblox", "node", "any")
SCALES = ("", "small", "medium", "large")
LEVELS = ("none", "gated", "perfected")
KNOB_TYPES = ("string", "int", "float", "bool", "choice")
MANIFEST = "pack.json"

_ID_RE = re.compile(r"^[a-z0-9][a-z0-9_-]*(\.[a-z0-9][a-z0-9_-]*)+$")
_SEMVER_RE = re.compile(r"^(\d+)\.(\d+)\.(\d+)(?:-([0-9A-Za-z.-]+))?$")
_SKIP_DIRS = {"node_modules", "__pycache__", ".git", ".pytest_cache", "dist", "build", ".godot"}
_SKIP_NAMES = {MANIFEST, "SKILL.json", ".prosper.json", "regen-evidence.json"}
_SKIP_SUFFIXES = {".pyc", ".log", ".map", ".zip"}


# ── semver ────────────────────────────────────────────────────────────────

def parse_version(v: str) -> Tuple[int, int, int, Tuple]:
    m = _SEMVER_RE.match((v or "").strip())
    if not m:
        raise ValueError(f"not a semver version: {v!r}")
    pre = tuple(int(p) if p.isdigit() else p for p in (m.group(4) or "").split(".")) if m.group(4) else ()
    return int(m.group(1)), int(m.group(2)), int(m.group(3)), pre


def _key(v: str):
    a, b, c, pre = parse_version(v)
    # a release outranks its pre-releases
    return (a, b, c, 1, ()) if not pre else (a, b, c, 0, tuple((0, p) if isinstance(p, int) else (1, p) for p in pre))


def compare(a: str, b: str) -> int:
    ka, kb = _key(a), _key(b)
    return (ka > kb) - (ka < kb)


def bump(v: str, part: str = "patch") -> str:
    a, b, c, _ = parse_version(v)
    if part == "major":
        return f"{a + 1}.0.0"
    if part == "minor":
        return f"{a}.{b + 1}.0"
    return f"{a}.{b}.{c + 1}"


def satisfies(version: str, rng: str) -> bool:
    """npm-style ranges: '*', exact '1.2.3', '^1.2.0', '~1.2.0', '>=1.0.0', '<2.0.0', and space-joined ANDs."""
    rng = (rng or "*").strip()
    if rng in ("", "*", "x"):
        return True
    for term in rng.split():
        if not _term_ok(version, term):
            return False
    return True


def _term_ok(v: str, t: str) -> bool:
    m = re.match(r"^(\^|~|>=|<=|>|<|=)?(\d+\.\d+\.\d+(?:-[0-9A-Za-z.-]+)?)$", t)
    if not m:
        raise ValueError(f"bad version range term: {t!r}")
    op, base = m.group(1) or "=", m.group(2)
    c = compare(v, base)
    if op == "=":
        return c == 0
    if op == ">=":
        return c >= 0
    if op == "<=":
        return c <= 0
    if op == ">":
        return c > 0
    if op == "<":
        return c < 0
    a, b, _, _ = parse_version(base)
    if c < 0:
        return False
    if op == "~":
        return compare(v, f"{a}.{b + 1}.0") < 0
    if a > 0:                       # ^
        return compare(v, f"{a + 1}.0.0") < 0
    if b > 0:
        return compare(v, f"0.{b + 1}.0") < 0
    return compare(v, f"0.0.{parse_version(base)[2] + 1}") < 0


# ── content hash ──────────────────────────────────────────────────────────

def iter_content(root: Path) -> Iterable[Path]:
    for p in sorted(Path(root).rglob("*")):
        if not p.is_file():
            continue
        rel = p.relative_to(root)
        if any(part in _SKIP_DIRS or (part.startswith(".") and part not in (".",)) for part in rel.parts):
            continue
        if p.name in _SKIP_NAMES or p.suffix.lower() in _SKIP_SUFFIXES:
            continue
        yield p


def content_hash(root: Path) -> Dict[str, Any]:
    h, n, size = hashlib.sha256(), 0, 0
    for p in iter_content(root):
        rel = p.relative_to(root).as_posix()
        data = p.read_bytes()
        h.update(rel.encode() + b"\0" + hashlib.sha256(data).digest())
        n, size = n + 1, size + len(data)
    return {"hash": h.hexdigest(), "files": n, "bytes": size}


def content_hash_paths(root: Path, paths: List[str]) -> Dict[str, Any]:
    """Hash for a pack whose files are listed as paths (files or directories) relative to ``root``."""
    h, n, size = hashlib.sha256(), 0, 0
    root = Path(root)
    files: List[Path] = []
    for rel in sorted(paths):
        p = root / rel
        if p.is_dir():
            files += list(iter_content(p))
        elif p.is_file():
            files.append(p)
    for p in sorted(set(files)):
        data = p.read_bytes()
        h.update(p.relative_to(root).as_posix().encode() + b"\0" + hashlib.sha256(data).digest())
        n, size = n + 1, size + len(data)
    return {"hash": h.hexdigest(), "files": n, "bytes": size}


# ── manifest ──────────────────────────────────────────────────────────────

def new_manifest(**kw: Any) -> Dict[str, Any]:
    m: Dict[str, Any] = {
        "schema": SCHEMA, "id": "", "name": "", "kind": "template", "version": "1.0.0", "engine": "any",
        "family": "", "scale": "", "summary": "", "requires": [], "recommends": [], "provides": [], "needs": [],
        "license": {"code": "", "assets": []},
        "verified": {"level": "none", "gate": "", "at": 0, "pipeline": "", "hash": ""},
        "knobs": [], "source": {"origin": "build", "ref": ""}, "content": {"hash": "", "files": 0, "bytes": 0},
    }
    m.update(kw)
    return m


def validate(m: Dict[str, Any]) -> List[str]:
    """Problems with a manifest (empty list = valid)."""
    errs: List[str] = []
    if not isinstance(m, dict):
        return ["manifest is not an object"]
    if m.get("schema") != SCHEMA:
        errs.append(f"schema must be {SCHEMA}")
    if not _ID_RE.match(str(m.get("id", ""))):
        errs.append(f"id {m.get('id')!r} must look like 'engine.name[.scale]' (lowercase, dot-separated)")
    if not str(m.get("name", "")).strip():
        errs.append("name is empty")
    if m.get("kind") not in KINDS:
        errs.append(f"kind must be one of {KINDS}")
    try:
        parse_version(str(m.get("version", "")))
    except ValueError as e:
        errs.append(str(e))
    if m.get("engine") not in ENGINES:
        errs.append(f"engine must be one of {ENGINES}")
    if m.get("scale", "") not in SCALES:
        errs.append(f"scale must be one of {SCALES}")
    for i, r in enumerate(m.get("requires") or []):
        if not isinstance(r, dict) or not r.get("id"):
            errs.append(f"requires[{i}] needs an id")
            continue
        try:
            satisfies("0.0.0", r.get("range", "*"))
        except ValueError as e:
            errs.append(f"requires[{i}] ({r['id']}): {e}")
    for f in ("provides", "needs"):
        if not all(isinstance(x, str) and x for x in (m.get(f) or [])):
            errs.append(f"{f} must be a list of non-empty strings")
    v = m.get("verified") or {}
    if v.get("level", "none") not in LEVELS:
        errs.append(f"verified.level must be one of {LEVELS}")
    if v.get("level", "none") != "none" and not v.get("gate"):
        errs.append("a verified pack must name the gate it passed (verified.gate)")
    st = m.get("store")
    if st is not None:
        if not isinstance(st, dict) or not isinstance(st.get("price_usd", 0), (int, float)) or isinstance(st.get("price_usd", 0), bool) or st.get("price_usd", 0) < 0:
            errs.append("store.price_usd must be a number >= 0")
        if isinstance(st, dict) and st.get("tier", "free") not in ("free", "pro", "studio"):
            errs.append("store.tier must be free, pro or studio")
    sg = m.get("signature")
    if sg is not None and (not isinstance(sg, dict) or sg.get("alg") != "ed25519" or not sg.get("sig") or not sg.get("key_id")):
        errs.append("signature must be {alg: ed25519, key_id, sig, ...}")
    seen = set()
    for i, k in enumerate(m.get("knobs") or []):
        name = (k or {}).get("name", "")
        if not re.match(r"^[a-z][a-z0-9_]*$", name):
            errs.append(f"knobs[{i}].name {name!r} must be snake_case")
        if name in seen:
            errs.append(f"duplicate knob {name!r}")
        seen.add(name)
        t = (k or {}).get("type")
        if t not in KNOB_TYPES:
            errs.append(f"knob {name!r}: type must be one of {KNOB_TYPES}")
            continue
        errs.extend(_knob_problems(k))
    return errs


def _knob_problems(k: Dict[str, Any]) -> List[str]:
    name, t = k.get("name"), k.get("type")
    if "default" not in k:
        return [f"knob {name!r} needs a default"]
    problems = knob_value_problems(k, k["default"])
    return [f"knob {name!r} default: {p}" for p in problems]


def knob_value_problems(k: Dict[str, Any], value: Any) -> List[str]:
    t = k.get("type")
    if t == "choice":
        if not k.get("choices"):
            return ["choice knob needs choices"]
        return [] if value in k["choices"] else [f"{value!r} is not one of {k['choices']}"]
    if t == "bool":
        return [] if isinstance(value, bool) else ["must be true or false"]
    if t == "string":
        return [] if isinstance(value, str) else ["must be a string"]
    if t in ("int", "float"):
        if isinstance(value, bool) or not isinstance(value, (int, float)) or (t == "int" and not isinstance(value, int)):
            return [f"must be {'an integer' if t == 'int' else 'a number'}"]
        if "min" in k and value < k["min"]:
            return [f"below minimum {k['min']}"]
        if "max" in k and value > k["max"]:
            return [f"above maximum {k['max']}"]
    return []


def read(path: Path) -> Dict[str, Any]:
    p = Path(path)
    p = p / MANIFEST if p.is_dir() else p
    return json.loads(p.read_text(encoding="utf-8"))


def write(path: Path, m: Dict[str, Any]) -> None:
    p = Path(path)
    p = p / MANIFEST if p.is_dir() else p
    p.write_text(json.dumps(m, indent=2, sort_keys=False) + "\n", encoding="utf-8")


def drifted(m: Dict[str, Any], root: Path) -> bool:
    """True when the pack's content changed since the gate last passed it."""
    vh = (m.get("verified") or {}).get("hash", "")
    return bool(vh) and vh != content_hash(root)["hash"]


# ── dependency resolution ─────────────────────────────────────────────────

def resolve(root_id: str, packs: Dict[str, Dict[str, Any]]) -> Dict[str, Any]:
    """Walk ``requires`` from ``root_id``. Returns {"order": [ids, dependencies first], "problems": [...]}.

    Problems: missing pack, version outside the range, dependency cycle, engine mismatch."""
    order: List[str] = []
    problems: List[str] = []
    state: Dict[str, int] = {}

    def visit(pid: str, via: Optional[str], rng: str, stack: List[str]) -> None:
        m = packs.get(pid)
        if m is None:
            problems.append(f"{via or 'root'} requires {pid}, which is not installed")
            return
        if via and not satisfies(m["version"], rng):
            problems.append(f"{via} requires {pid} {rng}, installed {m['version']}")
        if state.get(pid) == 2:
            return
        if state.get(pid) == 1:
            problems.append("dependency cycle: " + " -> ".join(stack + [pid]))
            return
        state[pid] = 1
        for r in m.get("requires") or []:
            dep = packs.get(r["id"])
            if dep and via is None and m.get("engine") not in ("any", dep.get("engine")) and dep.get("engine") != "any":
                problems.append(f"{pid} ({m['engine']}) requires {r['id']} ({dep['engine']}): engine mismatch")
            visit(r["id"], pid, r.get("range", "*"), stack + [pid])
        state[pid] = 2
        order.append(pid)

    visit(root_id, None, "*", [])
    return {"order": order, "problems": problems}


def unmet_needs(pack_ids: List[str], packs: Dict[str, Dict[str, Any]]) -> List[str]:
    """Capabilities some pack needs that no pack in the set provides (the host/glue may still provide them)."""
    provided = {c for i in pack_ids for c in packs[i].get("provides", [])}
    return sorted({c for i in pack_ids for c in packs[i].get("needs", []) if c not in provided})

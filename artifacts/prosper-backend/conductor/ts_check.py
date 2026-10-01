"""Type-check a merged TypeScript build for the mistakes that crash at runtime.

esbuild strips types without checking them, so `this.input.intent()` on a class that has no
`intent` method only fails once the game is running. Running `tsc --noEmit` over the units
finds it at build time and names the file and the member. Only the error classes that are real
runtime defects are kept: a missing member on another object, a wrong argument count, calling a
non-function, a type-only import used as a value, an unknown name. Undeclared `this.x = ...`
fields and unresolvable third-party modules are noise and are dropped.
"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Any, Dict, List

# TS2339/TS2551 missing member, TS2554/TS2555 argument count, TS2349 not callable,
# TS1361/TS1362 type-only import used as a value, TS2304 unknown name.
_KEEP = {"TS2339", "TS2551", "TS2554", "TS2555", "TS2349", "TS1361", "TS1362", "TS2304"}
_ERR_RE = re.compile(r"^(?P<file>.+?)\((?P<line>\d+),(?P<col>\d+)\): error (?P<code>TS\d+): (?P<msg>.*)$")
_MEMBER_CODES = {"TS2339", "TS2551"}


def _on_this(line_text: str, col: int) -> bool:
    """True when the flagged property is accessed directly on `this` (an undeclared field)."""
    return line_text[:max(col - 1, 0)].rstrip().endswith("this.")


def check(units_dir: Path, timeout: int = 120) -> List[Dict[str, Any]]:
    """[{unit, file, line, code, message}] for the runtime-relevant type errors in units_dir."""
    units_dir = Path(units_dir)
    tsc = shutil.which("tsc")
    if not tsc or not any(units_dir.glob("*/**/*.ts")):
        return []
    cfg = {"compilerOptions": {
        "noEmit": True, "target": "ES2022", "module": "ESNext", "moduleResolution": "bundler",
        "strict": False, "noImplicitAny": False, "skipLibCheck": True, "types": [],
        "lib": ["ES2022", "DOM", "DOM.Iterable"], "allowImportingTsExtensions": True},
        "include": [f"{units_dir.resolve().as_posix()}/*/**/*.ts"]}
    with tempfile.TemporaryDirectory() as tmp:
        cfg_path = Path(tmp) / "tsconfig.json"
        cfg_path.write_text(json.dumps(cfg))
        try:
            out = subprocess.run([tsc, "-p", str(cfg_path), "--pretty", "false"], capture_output=True,
                                 text=True, timeout=timeout, cwd=str(units_dir.resolve())).stdout
        except Exception:
            return []
    found: List[Dict[str, Any]] = []
    cache: Dict[str, List[str]] = {}
    base = units_dir.resolve()
    for raw in out.splitlines():
        m = _ERR_RE.match(raw.strip())
        if not m or m.group("code") not in _KEEP:
            continue
        rel = m.group("file")
        path = str((base / rel).resolve())
        if m.group("code") in _MEMBER_CODES:
            if path not in cache:
                try:
                    cache[path] = Path(path).read_text(encoding="utf-8", errors="replace").splitlines()
                except Exception:
                    cache[path] = []
            ln, col = int(m.group("line")), int(m.group("col"))
            if 0 < ln <= len(cache[path]) and _on_this(cache[path][ln - 1], col):
                continue
        found.append({"unit": rel.split("/", 1)[0], "file": rel, "line": int(m.group("line")),
                      "code": m.group("code"), "message": m.group("msg")})
    return found


def summarize(issues: List[Dict[str, Any]], limit: int = 12) -> str:
    return "\n".join(f"{i['file']}:{i['line']} {i['code']} {i['message']}" for i in issues[:limit])


def owner(issues: List[Dict[str, Any]], known_units: set) -> str:
    """The unit with the most errors among the known units ('' when none qualifies)."""
    counts: Dict[str, int] = {}
    for i in issues:
        if i["unit"] in known_units:
            counts[i["unit"]] = counts.get(i["unit"], 0) + 1
    return max(counts, key=counts.get) if counts else ""


# ── cross-unit import check ──────────────────────────────────────────────────

_IMPORT_RE = re.compile(r"""(?:\bfrom\s*|\bimport\s*\(\s*|\bimport\s+)['"](\.{1,2}/[^'"]+)['"]""")
_EXPORT_RE = re.compile(r"export\s+(?:default\s+)?(?:async\s+)?(?:function|class|const|let|var|enum|type|interface)\s+(\w+)|export\s*\{([^}]*)\}")
_SRC_EXT = (".ts", ".tsx", ".js", ".jsx", ".mjs")
_ASSET_EXT = (".json", ".png", ".jpg", ".jpeg", ".webp", ".glb", ".gltf", ".bin", ".mp3", ".ogg", ".wav", ".css", ".svg", ".html", ".txt", ".wasm")
_SKIP_DIRS = {"prosper", "node_modules", "assets", "contracts", "design_subagent", "asset_manifest"}


def _candidates(path: str) -> List[str]:
    stem = path.rsplit(".", 1)[0] if path.endswith(_SRC_EXT) else path
    out = [path] + [stem + e for e in _SRC_EXT]
    out += [path.rstrip("/") + "/index" + e for e in _SRC_EXT]
    return out


def cross_unit_imports(units_dir: Path) -> Dict[str, List[str]]:
    """{importing unit: [relative imports that resolve nowhere]} for a merged three.js tree.

    An import is fine when it resolves inside the importing unit, or in the tree with every unit's
    folder overlaid (src/<unit>/x.ts reachable as src/<unit>/x.ts from any unit). Each defect names
    the real files and exports of the unit the path points at, so the owner can fix the path."""
    import posixpath
    units_dir = Path(units_dir)
    files: Dict[str, str] = {}
    unit_files: Dict[str, List[str]] = {}
    for p in units_dir.rglob("*"):
        if not p.is_file() or p.suffix not in _SRC_EXT:
            continue
        rel = p.relative_to(units_dir).as_posix()
        top = rel.split("/", 1)[0]
        if top in _SKIP_DIRS or "/node_modules/" in rel or rel.startswith("main.js") or "/" not in rel:
            continue
        files[rel] = ""
        unit_files.setdefault(top, []).append(rel)
    overlay = {rel.split("/", 1)[1] for rel in files}
    found: Dict[str, List[str]] = {}
    for rel in files:
        unit, inner = rel.split("/", 1)
        try:
            text = (units_dir / rel).read_text(encoding="utf-8", errors="replace")
        except Exception:
            continue
        for spec in dict.fromkeys(_IMPORT_RE.findall(text)):
            if spec.lower().endswith(_ASSET_EXT):
                continue
            own = posixpath.normpath(posixpath.join(posixpath.dirname(rel), spec))
            over = posixpath.normpath(posixpath.join(posixpath.dirname(inner), spec))
            if own.split("/", 1)[0] in _SKIP_DIRS:
                continue  # the probe shim, assets and contracts belong to the pipeline
            if any(c in files for c in _candidates(own)) or any(c in overlay for c in _candidates(over)):
                continue
            hint = ""
            for seg in over.split("/") + own.split("/"):
                if seg in unit_files and seg != unit:
                    names = []
                    for f in unit_files[seg][:12]:
                        body = (units_dir / f).read_text(encoding="utf-8", errors="replace")
                        ex = [a or b for a, b in _EXPORT_RE.findall(body)]
                        names.append(f"{f.split('/', 1)[1]} exports {', '.join(x.strip() for e in ex for x in e.split(',') if x.strip())[:80] or 'nothing'}")
                    hint = f"; unit {seg} has: " + " | ".join(names)
                    break
            found.setdefault(unit, []).append(f"{inner}: import '{spec}' resolves to no file{hint}")
    return found


def unwired_units(units_dir: Path, integration: str = "integration_pass") -> Dict[str, str]:
    """{unit: summary of its files and exports} for gameplay units the integration unit never imports.

    The integration unit owns the entry point: it must import and start every gameplay unit. When it
    ships only helpers (an event bus, a state machine) nothing runs and the merger boots whatever
    library is left (T7 dd83ac34: the scene renderer, silent, `no-boot`)."""
    import posixpath
    units_dir = Path(units_dir)
    files: Dict[str, Path] = {}
    unit_files: Dict[str, List[str]] = {}
    for p in units_dir.rglob("*"):
        if not p.is_file() or p.suffix not in _SRC_EXT:
            continue
        rel = p.relative_to(units_dir).as_posix()
        top = rel.split("/", 1)[0]
        if top in _SKIP_DIRS or "/" not in rel or rel.startswith("main.js"):
            continue
        files[rel] = p
        unit_files.setdefault(top, []).append(rel)
    if integration not in unit_files:
        return {}
    overlay: Dict[str, str] = {}
    for rel in files:
        overlay[rel.split("/", 1)[1]] = rel.split("/", 1)[0]
    imported = set()
    for rel in unit_files[integration]:
        inner = rel.split("/", 1)[1]
        try:
            text = files[rel].read_text(encoding="utf-8", errors="replace")
        except Exception:
            continue
        for spec in _IMPORT_RE.findall(text):
            own = posixpath.normpath(posixpath.join(posixpath.dirname(rel), spec))
            over = posixpath.normpath(posixpath.join(posixpath.dirname(inner), spec))
            for c in _candidates(own):
                if c in files:
                    imported.add(c.split("/", 1)[0])
            for c in _candidates(over):
                if c in overlay:
                    imported.add(overlay[c])
    out: Dict[str, str] = {}
    for unit, fl in unit_files.items():
        if unit == integration or unit in imported:
            continue
        names = []
        for f in fl[:10]:
            body = files[f].read_text(encoding="utf-8", errors="replace")
            ex = [x.strip() for a, b in _EXPORT_RE.findall(body) for x in (a or b).split(",") if x.strip()]
            names.append(f"{f.split('/', 1)[1]} exports {', '.join(ex)[:90] or 'nothing'}")
        out[unit] = " | ".join(names)
    return out

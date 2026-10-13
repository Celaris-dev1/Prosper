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
# Parse errors break the bundle itself: esbuild refuses the file, and the merger then falls back to a library-only bundle that never boots
# (Platformer 3D: `{ Hud as any, Menus }` inside an object literal, "no-boot" with nothing in the console).
_SYNTAX = {"TS1002", "TS1003", "TS1005", "TS1006", "TS1009", "TS1011", "TS1068", "TS1109", "TS1110", "TS1128", "TS1131", "TS1135",
           "TS1136", "TS1137", "TS1138", "TS1144", "TS1160", "TS1161", "TS1434"}
_KEEP = {"TS2339", "TS2551", "TS2554", "TS2555", "TS2349", "TS1361", "TS1362", "TS2304"} | _SYNTAX
_ERR_RE = re.compile(r"^(?P<file>.+?)\((?P<line>\d+),(?P<col>\d+)\): error (?P<code>TS\d+): (?P<msg>.*)$")
_MEMBER_CODES = {"TS2339", "TS2551"}


_WS_RUN = re.compile(r"\s+")   # kept out of the f-string below: a backslash may not sit inside an f-string expression before Python 3.12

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
        # `window.__prosperState = ...` is required by the play-gate contract; TS cannot know the property, JS does not care
        if "on type 'Window & typeof globalThis'" in m.group("msg") or "on type 'Window'" in m.group("msg"):
            continue
        # tests are never bundled into the game: their type errors (jest globals, mocks) are not runtime defects
        if ".test." in rel or ".spec." in rel or "/__tests__/" in rel or "/tests/" in rel:
            continue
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
        if path not in cache:
            try:
                cache[path] = Path(path).read_text(encoding="utf-8", errors="replace").splitlines()
            except Exception:
                cache[path] = []
        _ln = int(m.group("line"))
        _src = cache[path][_ln - 1].strip()[:140] if 0 < _ln <= len(cache[path]) else ""
        found.append({"unit": rel.split("/", 1)[0], "file": rel, "line": _ln,
                      "code": m.group("code"), "message": m.group("msg"), "src": _src})
    return found


def summarize(issues: List[Dict[str, Any]], limit: int = 24, per_unit: int = 6) -> str:
    """Type errors for the evidence, spread over the units that have them: the first 12 used to be all one unit's
    (arena_world), hiding the integration unit's own const-assignment error (T7)."""
    by_unit: Dict[str, List[Dict[str, Any]]] = {}
    for i in issues:
        by_unit.setdefault(i.get("unit") or i["file"].split("/", 1)[0], []).append(i)
    picked: List[Dict[str, Any]] = []
    for _, lst in sorted(by_unit.items(), key=lambda kv: -len(kv[1])):
        picked.extend(lst[:per_unit])
    return "\n".join(f"{i['file']}:{i['line']} {i['code']} {i['message']}" + (f"   | {i['src']}" if i.get("src") else "")
                     for i in picked[:limit])


def owner(issues: List[Dict[str, Any]], known_units: set) -> str:
    """The unit with the most errors among the known units ('' when none qualifies)."""
    counts: Dict[str, int] = {}
    for i in issues:
        if i["unit"] in known_units:
            counts[i["unit"]] = counts.get(i["unit"], 0) + 1
    return max(counts, key=counts.get) if counts else ""


# ── cross-unit import check, repair and wiring ───────────────────────────────

import posixpath

_IMPORT_RE = re.compile(r"""(?:\bfrom\s*|\bimport\s*\(\s*|\bimport\s+)['"](\.{1,2}/[^'"]+)['"]""")
_NAMED_RE = re.compile(r"""import\s+(?:type\s+)?(?:[\w$]+\s*,\s*)?\{([^}]*)\}\s*from\s*['"](\.{1,2}/[^'"]+)['"]""")
_BARE_RE = re.compile(r"""(?:^|\n)\s*(?:import|export)\s+(?:[^'"\n]*?\s+from\s+)?['"]([^./'"][^'"]*)['"]""")
_EXPORT_RE = re.compile(r"export\s+(?:default\s+)?(?:async\s+)?(?:function|class|const|let|var|enum|type|interface)\s+(\w+)|export\s*\{([^}]*)\}")
_STAR_RE = re.compile(r"""export\s*\*\s*(?:as\s+\w+\s*)?from\s*['"](\.{1,2}/[^'"]+)['"]""")
_SRC_EXT = (".ts", ".tsx", ".js", ".jsx", ".mjs")
_ASSET_EXT = (".json", ".png", ".jpg", ".jpeg", ".webp", ".glb", ".gltf", ".bin", ".mp3", ".ogg", ".wav", ".css", ".svg", ".html", ".txt", ".wasm")
_SKIP_DIRS = {"prosper", "node_modules", "assets", "contracts", "design_subagent", "asset_manifest"}


def _candidates(path: str) -> List[str]:
    stem = path.rsplit(".", 1)[0] if path.endswith(_SRC_EXT) else path
    out = [path] + [stem + e for e in _SRC_EXT]
    out += [path.rstrip("/") + "/index" + e for e in _SRC_EXT]
    return out


def _scan(units_dir: Path):
    """({relative path: unit}, {unit: [relative paths]}) for the gameplay source files."""
    files: Dict[str, str] = {}
    unit_files: Dict[str, List[str]] = {}
    for p in Path(units_dir).rglob("*"):
        if not p.is_file() or p.suffix not in _SRC_EXT:
            continue
        rel = p.relative_to(units_dir).as_posix()
        top = rel.split("/", 1)[0]
        if top in _SKIP_DIRS or "/node_modules/" in rel or rel.startswith("main.js") or "/" not in rel:
            continue
        # tests are never bundled: their imports (bootstrap.test.ts -> './bootstrap') must not fail the build
        if ".test." in p.name or ".spec." in p.name or "/tests/" in rel or "/__tests__/" in rel:
            continue
        files[rel] = top
        unit_files.setdefault(top, []).append(rel)
    return files, unit_files


def _exports(units_dir: Path, rel: str, files: Dict[str, str], depth: int = 2) -> set:
    """Names a source file exports, following `export * from` and `export { x } from` re-exports."""
    try:
        body = (Path(units_dir) / rel).read_text(encoding="utf-8", errors="replace")
    except Exception:
        return set()
    names = set()
    for a, b in _EXPORT_RE.findall(body):
        if a:
            names.add(a)
        for part in b.split(","):
            part = part.strip()
            if part:
                names.add(re.split(r"\s+as\s+", part)[-1].strip())
    if depth:
        for spec in _STAR_RE.findall(body):
            tgt = next((c for c in _candidates(posixpath.normpath(posixpath.join(posixpath.dirname(rel), spec))) if c in files), None)
            if tgt:
                names |= _exports(units_dir, tgt, files, depth - 1)
    return names


def repair_relative_imports(units_dir: Path) -> List[str]:
    """Rewrite relative imports that point at the wrong place into ones the bundler can resolve.

    Units write `../enemy_waves/index.js` as if every unit's src/ were one folder, but each unit is its
    own folder (`enemy_waves/src/enemy_waves/index.ts`) and the bundler resolves paths physically. When
    the target exists in the overlaid tree, point the import at the real file. A directory with sources
    and no index gets a barrel index.ts. Returns a log of the changes."""
    units_dir = Path(units_dir)
    files, unit_files = _scan(units_dir)
    log: List[str] = []

    # barrels for source folders that other units import as a directory (src/<dir>/index.*)
    overlay_dirs: Dict[str, List[str]] = {}
    for rel in files:
        inner = rel.split("/", 1)[1]
        overlay_dirs.setdefault(posixpath.dirname(inner), []).append(rel)
    needed: set = set()
    for rel in files:
        inner = rel.split("/", 1)[1]
        try:
            text = (units_dir / rel).read_text(encoding="utf-8", errors="replace")
        except Exception:
            continue
        for spec in _IMPORT_RE.findall(text):
            if spec.lower().endswith(_ASSET_EXT):
                continue
            over = posixpath.normpath(posixpath.join(posixpath.dirname(inner), spec))
            m = re.match(r"(.+)/index(?:\.\w+)?$", over)
            if m and m.group(1) in overlay_dirs and not any(c in {r.split("/", 1)[1] for r in files} for c in _candidates(over)):
                needed.add(m.group(1))
    for d in sorted(needed):
        members = [r for r in overlay_dirs[d] if not posixpath.basename(r).startswith("index.")]
        owners = {files[r] for r in members}
        if len(owners) != 1 or not members:
            continue
        unit = next(iter(owners))
        body = "".join(f"export * from './{posixpath.splitext(posixpath.basename(r))[0]}.js';\n" for r in sorted(members))
        target = units_dir / unit / d / "index.ts"
        if not target.exists():
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text("// Generated barrel: this folder had no index.\n" + body, encoding="utf-8")
            log.append(f"{unit}/{d}/index.ts: generated barrel over {len(members)} file(s)")
    files, unit_files = _scan(units_dir)
    overlay: Dict[str, List[str]] = {}
    for rel in files:
        overlay.setdefault(rel.split("/", 1)[1], []).append(rel)

    for rel in list(files):
        unit, inner = rel.split("/", 1)
        path = units_dir / rel
        try:
            text = path.read_text(encoding="utf-8", errors="replace")
        except Exception:
            continue
        new_text = text
        for spec in dict.fromkeys(_IMPORT_RE.findall(text)):
            if spec.lower().endswith(_ASSET_EXT):
                continue
            own = posixpath.normpath(posixpath.join(posixpath.dirname(rel), spec))
            if own.split("/", 1)[0] in _SKIP_DIRS or any(c in files for c in _candidates(own)):
                continue
            over = posixpath.normpath(posixpath.join(posixpath.dirname(inner), spec))
            hits = [overlay[c][0] for c in _candidates(over) if c in overlay and len(overlay[c]) == 1]
            if not hits:
                # The model's layout guess names the unit but not the real folders ('../../arena_world/src/
                # index.js'): find the unit among the path segments and match the file by name.
                # a segment can name the unit ('arena_world') or a folder inside it ('effects' in effects_system/src/effects)
                dir_unit: Dict[str, str] = {}
                for u2, fl2 in unit_files.items():
                    for f2 in fl2:
                        for d2 in posixpath.dirname(f2).split("/")[1:]:
                            if d2 not in ("src", "tests", "test", "lib", "dist"):
                                dir_unit[d2] = u2 if dir_unit.get(d2, u2) == u2 else ""
                seg = ""
                for q in reversed(own.split("/") + over.split("/")):
                    cand = q if q in unit_files else dir_unit.get(q, "")
                    if cand and cand != unit:
                        seg = cand
                        break
                base = posixpath.splitext(posixpath.basename(spec.rstrip("/")))[0]
                if seg:
                    same = [f for f in unit_files[seg] if posixpath.splitext(posixpath.basename(f))[0] == base]
                    if len(same) == 1:
                        hits = [same[0]]
                    elif not same and base == "index":
                        dirs: Dict[str, int] = {}
                        for f in unit_files[seg]:
                            dirs[posixpath.dirname(f)] = dirs.get(posixpath.dirname(f), 0) + 1
                        if dirs:
                            d = max(dirs, key=dirs.get)
                            members = [f for f in unit_files[seg] if posixpath.dirname(f) == d]
                            body = "".join(f"export * from './{posixpath.splitext(posixpath.basename(f))[0]}.js';\n"
                                           for f in sorted(members))
                            bt = units_dir / d / "index.ts"
                            if not bt.exists():
                                bt.write_text("// Generated barrel: this folder had no index.\n" + body, encoding="utf-8")
                                log.append(f"{d}/index.ts: generated barrel over {len(members)} file(s)")
                            files[d + "/index.ts"] = seg
                            unit_files[seg].append(d + "/index.ts")
                            hits = [d + "/index.ts"]
            if not hits:
                continue
            tgt = hits[0]
            ext = posixpath.splitext(spec)[1] if spec.endswith(_SRC_EXT) else ""
            rel_new = posixpath.relpath(posixpath.splitext(tgt)[0], posixpath.dirname(rel))
            if not rel_new.startswith("."):
                rel_new = "./" + rel_new
            if ext == "" and posixpath.basename(posixpath.splitext(tgt)[0]) == "index" and spec.rstrip("/").endswith("index") is False:
                pass
            new_spec = rel_new + (".js" if ext in (".js", ".ts", ".mjs") else ext)
            new_text = re.sub(r"""(['"])""" + re.escape(spec) + r"""\1""", lambda m: m.group(1) + new_spec + m.group(1), new_text)
            log.append(f"{rel}: '{spec}' -> '{new_spec}'")
        if new_text != text:
            path.write_text(new_text, encoding="utf-8")
    return log


# Classes that live in three/addons, not on the core THREE namespace: `new THREE.FontLoader()` throws "is not a constructor" at load.
_ADDON_ONLY = ("FontLoader", "TextGeometry", "OrbitControls", "GLTFLoader", "FBXLoader", "OBJLoader", "DRACOLoader", "RGBELoader",
               "PointerLockControls", "FirstPersonControls", "TransformControls", "EffectComposer", "RenderPass", "UnrealBloomPass",
               "ShaderPass", "OutputPass", "CSS2DRenderer", "CSS2DObject", "CSS3DRenderer", "Sky", "Water", "SkeletonUtils")
_ADDON_USE_RE = re.compile(r"(?<![\w.])THREE\.(" + "|".join(_ADDON_ONLY) + r")\b")


def addon_namespace_misuse(text: str) -> List[str]:
    """Names of addon-only classes used as `THREE.<Name>` in code (comments ignored)."""
    code = "\n".join(l for l in text.splitlines() if not l.lstrip().startswith(("//", "*", "/*")))
    return sorted(dict.fromkeys(_ADDON_USE_RE.findall(code)))


def _is_test_file(rel: str) -> bool:
    """Test files are never bundled (the entry is the integration unit's main), so their imports (chai, vitest) must not fail the gate."""
    inner = rel.split("/", 1)[-1]
    base = posixpath.basename(inner)
    return inner.startswith(("tests/", "test/")) or ".test." in base or ".spec." in base or base.startswith("test_")


def cross_unit_imports(units_dir: Path) -> Dict[str, List[str]]:
    """{importing unit: [problems]} for imports the bundler cannot resolve or whose names do not exist.

    Paths are resolved physically, exactly as the bundler does. Each problem names the real files and
    exports of the unit the import points at, so the owner can fix it."""
    units_dir = Path(units_dir)
    files, unit_files = _scan(units_dir)
    found: Dict[str, List[str]] = {}

    def surface(seg: str) -> str:
        names = []
        for f in unit_files.get(seg, [])[:12]:
            ex = sorted(_exports(units_dir, f, files))
            names.append(f"{f.split('/', 1)[1]} exports {', '.join(ex)[:90] or 'nothing'}")
        return "; unit " + seg + " has: " + " | ".join(names) if names else ""

    for rel in files:
        if _is_test_file(rel):
            continue
        unit, inner = rel.split("/", 1)
        try:
            text = (units_dir / rel).read_text(encoding="utf-8", errors="replace")
        except Exception:
            continue
        for spec in dict.fromkeys(_IMPORT_RE.findall(text)):
            if spec.lower().endswith(_ASSET_EXT):
                continue
            own = posixpath.normpath(posixpath.join(posixpath.dirname(rel), spec))
            if own.split("/", 1)[0] in _SKIP_DIRS:
                continue  # the probe shim, assets and contracts belong to the pipeline
            if not any(c in files for c in _candidates(own)):
                over = posixpath.normpath(posixpath.join(posixpath.dirname(inner), spec))
                seg = next((x for x in over.split("/") + own.split("/") if x in unit_files and x != unit), "")
                found.setdefault(unit, []).append(f"{inner}: import '{spec}' resolves to no file{surface(seg)}")
        for names_blob, spec in _NAMED_RE.findall(text):
            own = posixpath.normpath(posixpath.join(posixpath.dirname(rel), spec))
            tgt = next((c for c in _candidates(own) if c in files), None)
            if not tgt or own.split("/", 1)[0] in _SKIP_DIRS:
                continue
            have = _exports(units_dir, tgt, files)
            want = [re.sub(r"^type\s+", "", n.strip()).split(" as ")[0].strip() for n in names_blob.split(",") if n.strip()]
            missing = [n for n in want if n and n not in have]
            if missing and have:
                found.setdefault(unit, []).append(
                    f"{inner}: imports {', '.join(missing)} from '{spec}', which exports only {', '.join(sorted(have))[:600]}")
    # Bare specifiers: only `three` and `three/...` exist in the browser build. Anything else (a made-up
    # 'design-subagent' package) is bundled as a silent stub, so `combatDesign.boltSpeed` was undefined and
    # the unit threw at load (T7). Tell the owner to define the values itself.
    for rel in files:
        if _is_test_file(rel):
            continue
        try:
            text = (units_dir / rel).read_text(encoding="utf-8", errors="replace")
        except Exception:
            continue
        for spec in _BARE_RE.findall(text):
            if spec == "three" or spec.startswith(("three/", "prosper", "node:")):
                continue
            found.setdefault(files[rel], []).append(
                f"{rel.split('/', 1)[1]}: imports '{spec}', which is not a package in the browser build (only 'three' and "
                f"'three/addons/...' resolve; anything else is bundled as an empty stub). Define those values in this unit's own "
                f"file, or import a sibling unit by relative path")
    for rel in files:
        if _is_test_file(rel):
            continue
        try:
            text = (units_dir / rel).read_text(encoding="utf-8", errors="replace")
        except Exception:
            continue
        for name in addon_namespace_misuse(text):
            found.setdefault(files[rel], []).append(
                f"{rel.split('/', 1)[1]}: THREE.{name} does not exist on the core namespace (it throws '{name} is not a constructor' at load). "
                f"Import it: `import {{ {name} }} from 'three/addons/...'` (loaders, controls and postprocessing live there). For on-screen text "
                f"use a canvas texture or an HTML overlay, not TextGeometry")
    for u in found:
        found[u] = list(dict.fromkeys(found[u]))
    return found


def unwired_units(units_dir: Path, integration: str = "integration_pass") -> Dict[str, str]:
    """{unit: summary of its files and exports} for gameplay units the integration unit never imports.

    The integration unit owns the entry point: it must import and start every gameplay unit. When it
    ships only helpers (an event bus, a state machine) nothing runs and the merger boots whatever
    library is left (T7 dd83ac34: the scene renderer, silent, `no-boot`)."""
    units_dir = Path(units_dir)
    files, unit_files = _scan(units_dir)
    if integration not in unit_files:
        return {}
    imported = set()
    for rel in unit_files[integration]:
        try:
            text = (units_dir / rel).read_text(encoding="utf-8", errors="replace")
        except Exception:
            continue
        for spec in _IMPORT_RE.findall(text):
            own = posixpath.normpath(posixpath.join(posixpath.dirname(rel), spec))
            for c in _candidates(own):
                if c in files:
                    imported.add(files[c])
    out: Dict[str, str] = {}
    for unit, fl in unit_files.items():
        if unit == integration or unit in imported:
            continue
        names = []
        for f in fl[:10]:
            ex = sorted(_exports(units_dir, f, files))
            names.append(f"{f.split('/', 1)[1]} exports {', '.join(ex)[:90] or 'nothing'}")
        out[unit] = " | ".join(names)
    return out


def import_lines(units_dir: Path, importer: str = "integration_pass/src/integration/main.ts") -> List[str]:
    """Ready-to-paste `import {…} from '…'` lines for every gameplay unit, as seen from `importer`.

    One line per unit, from its barrel index when it has one, else from each file that exports something.
    Paths are physical (what the bundler resolves), so the integration unit never guesses a layout."""
    units_dir = Path(units_dir)
    files, unit_files = _scan(units_dir)
    own_unit = importer.split("/", 1)[0]
    start = posixpath.dirname(importer)
    out: List[str] = []
    for unit in sorted(unit_files):
        if unit == own_unit:
            continue
        rels = sorted(unit_files[unit])
        barrels = [r for r in rels if posixpath.basename(r).rsplit(".", 1)[0] == "index"]
        for rel in (barrels[:1] or rels):
            names = sorted(n for n in _exports(units_dir, rel, files) if n)
            if not names:
                continue
            spec = posixpath.relpath(rel.rsplit(".", 1)[0], start)
            if not spec.startswith("."):
                spec = "./" + spec
            out.append(f"import {{ {', '.join(names)} }} from '{spec}';")
    return out


_IMPORT_STMT_RE = re.compile(r"""import\s+(type\s+)?\{([^}]*)\}\s*from\s*(['"])(\.{1,2}/[^'"]+)\3\s*;?""")


def repair_named_imports(units_dir: Path) -> List[str]:
    """Move names a unit imports from the wrong file of a sibling unit to the file that exports them.

    The integration unit imports every name from a barrel (`combat/index`) that re-exports only one
    class; the rest live in `combat/constants.ts` and friends. When exactly one file of that unit
    exports a missing name, the import is split so each name comes from its real file."""
    units_dir = Path(units_dir)
    files, unit_files = _scan(units_dir)
    exports = {f: _exports(units_dir, f, files) for f in files}
    log: List[str] = []
    for rel in sorted(files):
        path = units_dir / rel
        try:
            text = path.read_text(encoding="utf-8", errors="replace")
        except Exception:
            continue
        changed = False

        def fix(m):
            nonlocal changed
            is_type, blob, q, spec = m.group(1) or "", m.group(2), m.group(3), m.group(4)
            own = posixpath.normpath(posixpath.join(posixpath.dirname(rel), spec))
            tgt = next((c for c in _candidates(own) if c in files), None)
            if not tgt or files[tgt] == files[rel] or own.split("/", 1)[0] in _SKIP_DIRS:
                return m.group(0)
            have = exports.get(tgt, set())
            if not have:
                return m.group(0)
            keep: List[str] = []
            moved: Dict[str, List[str]] = {}
            for tok in (t.strip() for t in blob.split(",") if t.strip()):
                name = re.sub(r"^type\s+", "", tok).split(" as ")[0].strip()
                if name in have:
                    keep.append(tok)
                    continue
                homes = [f for f in unit_files.get(files[tgt], []) if name in exports.get(f, set()) and f != tgt]
                if len(homes) == 1:
                    moved.setdefault(homes[0], []).append(tok)
                else:
                    keep.append(tok)
            if not moved:
                return m.group(0)
            changed = True
            ext = ".js" if spec.endswith(".js") else ""
            lines = []
            if keep:
                lines.append(f"import {is_type}{{ {', '.join(keep)} }} from {q}{spec}{q};")
            for home, toks in sorted(moved.items()):
                new = posixpath.relpath(home.rsplit(".", 1)[0], posixpath.dirname(rel))
                if not new.startswith("."):
                    new = "./" + new
                lines.append(f"import {is_type}{{ {', '.join(toks)} }} from {q}{new}{ext}{q};")
                log.append(f"{rel}: {', '.join(toks)} from '{spec}' -> '{new}{ext}'")
            return "\n".join(lines)

        new_text = _IMPORT_STMT_RE.sub(fix, text)
        if changed:
            path.write_text(new_text, encoding="utf-8")
    return log


_TYPE_DECL_RE = re.compile(r"^\s*export\s+(?:declare\s+)?(interface|type)\s+(\w+)", re.M)
_VALUE_DECL_RE = re.compile(r"^\s*export\s+(?:declare\s+)?(?:abstract\s+)?(?:default\s+)?(?:async\s+)?(?:class|function\*?|const|let|var|enum)\s+(\w+)", re.M)


def mark_type_imports(units_dir: Path) -> List[str]:
    """Rewrite `import { PhysicsState }` to `import { type PhysicsState }` when the name is only ever an interface or type alias.

    esbuild bundles one file at a time and cannot know an imported name is a type. Retained, the import fails with
    "No matching export", the merger falls back to a stub page and the game never boots (T7 main.ts importing
    PhysicsState). A `type` specifier is erased, so the bundle succeeds."""
    units_dir = Path(units_dir)
    files, _ = _scan(units_dir)
    types: set = set()
    values: set = set()
    texts: Dict[str, str] = {}
    for rel in files:
        try:
            t = (units_dir / rel).read_text(encoding="utf-8", errors="replace")
        except Exception:
            continue
        texts[rel] = t
        types.update(n for _, n in _TYPE_DECL_RE.findall(t))
        values.update(_VALUE_DECL_RE.findall(t))
    only_types = types - values
    log: List[str] = []
    if not only_types:
        return log
    for rel, text in texts.items():
        if not rel.endswith((".ts", ".tsx")):
            continue
        changed = False

        def fix(m):
            nonlocal changed
            if m.group(1):                      # `import type { ... }` already erased
                return m.group(0)
            toks = []
            hit = []
            for tok in (t.strip() for t in m.group(2).split(",") if t.strip()):
                name = tok.split(" as ")[0].strip()
                if name in only_types and not tok.startswith("type "):
                    toks.append("type " + tok)
                    hit.append(name)
                else:
                    toks.append(tok)
            if not hit:
                return m.group(0)
            changed = True
            log.append(f"{rel}: type-only import {', '.join(hit)}")
            return f"import {{ {', '.join(toks)} }} from {m.group(3)}{m.group(4)}{m.group(3)}"

        new = re.sub(r"""import\s+(type\s+)?\{([^}]*)\}\s*from\s*(['"])([^'"]+)\3""",
                     lambda m: fix(m) if m.group(4).startswith(".") else m.group(0), text)
        if changed:
            (units_dir / rel).write_text(new, encoding="utf-8")
    return log


_VOID_REF_RE = re.compile(r"^[ \t]*void\s+([A-Za-z_$][\w$]*)\s*;[ \t]*\r?\n?", re.M)
_TYPE_IMPORT_TOKEN_RE = re.compile(r"""import\s+(type\s+)?\{([^}]*)\}\s*from""")


def strip_void_type_refs(units_dir: Path) -> List[str]:
    """Delete `void SomeType;` statements where SomeType is only a type.

    Models silence an "unused import" by writing `void LapTimingEvent;`. An interface or type alias is erased from the bundle, so the
    statement throws `ReferenceError: LapTimingEvent is not defined` the moment the page loads, and the play gate fails a build whose only
    fault is that line (racing 227fdaa9). A name counts as a type when a unit exports it only as an interface or type alias, or when this
    file imports it with the `type` keyword."""
    units_dir = Path(units_dir)
    files, _ = _scan(units_dir)
    types: set = set()
    values: set = set()
    texts: Dict[str, str] = {}
    for rel in files:
        try:
            t = (units_dir / rel).read_text(encoding="utf-8", errors="replace")
        except Exception:
            continue
        texts[rel] = t
        types.update(n for _, n in _TYPE_DECL_RE.findall(t))
        values.update(_VALUE_DECL_RE.findall(t))
    only_types = types - values
    log: List[str] = []
    for rel, text in texts.items():
        if not rel.endswith((".ts", ".tsx")) or "void " not in text:
            continue
        local: set = set()
        for is_type, blob in _TYPE_IMPORT_TOKEN_RE.findall(text):
            for tok in (x.strip() for x in blob.split(",") if x.strip()):
                if is_type or tok.startswith("type "):
                    local.add(re.sub(r"^type\s+", "", tok).split(" as ")[-1].strip())
        gone: List[str] = []

        def drop(m):
            name = m.group(1)
            if name in local or name in only_types:
                gone.append(name)
                return ""
            return m.group(0)

        new = _VOID_REF_RE.sub(drop, text)
        if gone:
            (units_dir / rel).write_text(new, encoding="utf-8")
            log.append(f"{rel}: removed `void {'`, `void '.join(gone)}` (type names do not exist at runtime)")
    return log


_CLASS_RE = re.compile(r"^(?:export\s+)?(?:abstract\s+)?class\s+(\w+)[^{]*\{", re.M)
_METHOD_RE = re.compile(
    r"^ {2}(?:public\s+|static\s+|async\s+|override\s+)*(constructor|[A-Za-z]\w*)\s*\(([^)]*)\)\s*(?::\s*([^{;=]+))?\s*[{;]", re.M)
_IFACE_RE = re.compile(r"^(?:export\s+)?interface\s+(\w+)[^{]*\{([^}]*)\}", re.M)
_FUNC_RE = re.compile(r"^(?:export\s+)?(?:async\s+)?function\s+(\w+)\s*\(([^)]*)\)\s*(?::\s*([^{;=]+))?", re.M)


_GETTER_RE = re.compile(r"^ {2}(?:public\s+)?get\s+([A-Za-z]\w*)\s*\(\s*\)\s*(?::\s*([^{;]+))?", re.M)
_EMIT_RE = re.compile(r"\.emit\(\s*['\"]([\w:.\-]+)['\"]")
_ON_RE = re.compile(r"\.on\(\s*['\"]([\w:.\-]+)['\"]")
_FIELD_RE = re.compile(r"^ {2}(?:public\s+)?(?:static\s+)?(?:readonly\s+)([A-Za-z]\w*)\??\s*:\s*([^;=\n]+)", re.M)


_CONST_MAP_RE = re.compile(r"^export\s+const\s+([A-Z][A-Z0-9_]*|[A-Za-z]\w*)\s*(?::[^=\n]+)?=\s*(?:Object\.freeze\s*\(\s*)?\{(.*?)\n\}", re.M | re.S)
_CONST_KEY_RE = re.compile(r"^\s*([A-Za-z_]\w*)\s*:\s*(['\"][^'\"\n]{1,40}['\"]|-?\d+(?:\.\d+)?|true|false)\s*,?", re.M)


def missing_boot(units_dir: Path, integration: str = "integration_pass") -> str:
    """A message when the integration unit never starts the game, '' when it does (or has no sources yet).

    The unit may export checks (runSmokeTest, runChecklist ...) and build every system, yet never call anything at load time:
    the page is blank and the play gate says no-boot only after a merge and a browser run (Harbour Heist h01, five regens). A
    top-level call to an entry function (startGame/start/main/init/boot/run) in the integration unit's own files is the minimum."""
    units_dir = Path(units_dir)
    files, unit_files = _scan(units_dir)
    rels = [r for r in unit_files.get(integration, []) if r.endswith((".ts", ".tsx", ".js")) and not _is_test_file(r)]
    if not rels:
        return ""
    call = re.compile(r"^(?:void\s+|await\s+)?(?:window\.)?(?:startGame|start|main|init|initGame|boot|run|launch|bootstrap)\s*\(", re.M)
    event = re.compile(r"^(?:window|document)\.addEventListener\s*\(\s*['\"](?:DOMContentLoaded|load)['\"]", re.M)
    for rel in rels:
        try:
            t = (units_dir / rel).read_text(encoding="utf-8", errors="replace")
        except Exception:
            continue
        if call.search(t) or event.search(t):
            return ""
    return ("NO_BOOT: integration_pass never starts the game. Nothing runs at load time, so the page stays blank. In src/integration/main.ts "
            "add `export function startGame()` that creates the renderer, scene, camera and every unit's system, wires them, shows the "
            "title screen and starts the loop, and call `startGame();` at the END of that file at top level (never inside another "
            "function). Exporting checks such as runSmokeTest or runChecklist is not a boot.")


def constants_surface(units_dir: Path, limit_chars: int = 5000) -> List[str]:
    """Exported constant maps (EVENTS, SCENE_KEYS, CONFIG ...) with their real keys, one line each.

    The integration unit invented members of these maps (`EVENTS.detectionChaseEnd`, `.hudUpdate`, `.gameVictory`) on every
    regeneration of Harbour Heist h01, because the API surface listed classes and functions but not the keys of a frozen map.
    Only flat maps of literals count; nested config objects are skipped."""
    units_dir = Path(units_dir)
    files, unit_files = _scan(units_dir)
    out: List[str] = []
    used = 0
    for unit in sorted(unit_files):
        if unit == "integration_pass":
            continue
        for rel in sorted(unit_files[unit]):
            if not rel.endswith((".ts", ".tsx")) or _is_test_file(rel):
                continue
            try:
                t = (units_dir / rel).read_text(encoding="utf-8", errors="replace")
            except Exception:
                continue
            for m in _CONST_MAP_RE.finditer(t):
                keys = _CONST_KEY_RE.findall(m.group(2))
                if len(keys) < 2 or re.search(r"[{\[]", m.group(2)):      # a flat map of literals, not a nested object
                    continue
                line = (f"[{unit}] const {m.group(1)} (exact keys, no others exist; use `{m.group(1)}.KEY`, never a new name): "
                        + ", ".join(f"{k}={v}" for k, v in keys[:40]))
                if used + len(line) > limit_chars:
                    return out
                out.append(line)
                used += len(line)
    return out


def api_surface(units_dir: Path, limit_chars: int = 12000) -> List[str]:
    """One line per exported class, function or interface of every unit: constructor, public fields and methods, return types.

    The integration unit invented methods and argument counts (hud.showMenu(), UiHud.show()) because it only saw export names.
    Each unit gets its own share of the budget: with one shared cap the last unit alphabetically (ui_hud, the one the
    integration unit gets most wrong) was cut off entirely."""
    units_dir = Path(units_dir)
    files, unit_files = _scan(units_dir)
    units = [u for u in sorted(unit_files) if u != "integration_pass"]
    share = max(limit_chars // max(len(units), 1), 700)
    out: List[str] = []
    for unit in units:
        # only what the unit's barrel exports: helpers inside one unit would crowd out the others' real surface
        barrels = [r for r in unit_files[unit] if posixpath.basename(r).rsplit(".", 1)[0] == "index"]
        public = set()
        for b in barrels:
            public |= _exports(units_dir, b, files)
        lines: List[str] = []
        emits: set = set()
        listens: set = set()
        for rel in sorted(unit_files[unit]):
            if not rel.endswith((".ts", ".tsx")):
                continue
            try:
                t = (units_dir / rel).read_text(encoding="utf-8", errors="replace")
            except Exception:
                continue
            # A unit often declares `class X {}` and exports it with a trailing `export { X }`: those count, local helpers do not.
            fexp = _exports(units_dir, rel, files)
            # `export const registry = new StateRegistry()`: the class is the type of what the unit exports, so its members matter.
            inst = {c: v for v, c in re.findall(r"^export\s+const\s+(\w+)\s*(?::[^=\n]+)?=\s*new\s+(\w+)\s*\(", t, re.M)}
            fexp = fexp | set(inst)
            for m in _IFACE_RE.finditer(t):
                if m.group(1) not in fexp or (public and m.group(1) not in public):
                    continue
                fields = re.sub(r"\s+", " ", re.sub(r"//[^\n]*|/\*.*?\*/", "", m.group(2), flags=re.S)).strip().rstrip(";")
                if fields:
                    lines.append(f"interface {m.group(1)} {{ {fields[:240]} }}")
            for m in _CLASS_RE.finditer(t):
                if m.group(1) not in fexp or (public and m.group(1) not in public):
                    continue
                body = t[m.end():m.end() + 6000]
                parts = [f"{fm.group(1)}: {_WS_RUN.sub(' ', fm.group(2)).strip()}" for fm in _FIELD_RE.finditer(body)][:8]
                sigs = []
                for mm in _METHOD_RE.finditer(body):
                    name = mm.group(1)
                    if name.startswith("_") or name in ("if", "for", "while", "switch", "return"):
                        continue
                    ret = re.sub(r'\s+', ' ', mm.group(3) or '').strip()
                    sigs.append(f"{name}({_WS_RUN.sub(' ', mm.group(2)).strip()})" + (f": {ret}" if ret and name != "constructor" else ""))
                    if len(sigs) >= 10:
                        break
                getters = [f"{gm.group(1)}" + (f": {_WS_RUN.sub(' ', gm.group(2)).strip()}" if gm.group(2) else "")
                           for gm in _GETTER_RE.finditer(body)][:8]
                if sigs or parts or getters:
                    lines.append(f"{m.group(1)}" + (f" (the type of the exported `{inst[m.group(1)]}`)" if m.group(1) in inst else "") + ": " + ("fields " + ", ".join(parts) + "; " if parts else "")
                                 + ("getters (read as properties, no parentheses) " + ", ".join(getters) + "; " if getters else "")
                                 + "; ".join(sigs))
            emits.update(_EMIT_RE.findall(t))
            listens.update(_ON_RE.findall(t))
            for m in _FUNC_RE.finditer(t):
                if m.group(1) not in fexp or (public and m.group(1) not in public):
                    continue
                ret = re.sub(r'\s+', ' ', m.group(3) or '').strip()
                lines.append(f"function {m.group(1)}({_WS_RUN.sub(' ', m.group(2)).strip()})" + (f": {ret}" if ret else ""))
        if emits or listens:
            lines.append("bus events: " + ("emits " + ", ".join(sorted(emits)[:10]) if emits else "")
                         + ("; listens " + ", ".join(sorted(listens)[:10]) if listens else "")
                         + " (react to these with the event bus; there is no onStart/onRestart method)")
        # classes first (the objects the integration unit calls), then interfaces, then functions
        lines.sort(key=lambda l: (0 if not l.startswith(("interface ", "function ", "bus events")) else 1 if l.startswith("bus events") else 2 if l.startswith("interface ") else 3))
        used = 0
        for l in lines:
            if used + len(l) > share:
                continue
            out.append(f"[{unit}] {l}")
            used += len(l)
    return out


def surface_for_errors(units_dir: Path, problems: List[str], limit: int = 14) -> List[str]:
    """The api_surface lines of the types a compiler error names (`Property 'x' does not exist on type 'Menus'`, `new Screens(`).

    A patch call sees only the failing file, so it guessed members again (`registry.platforms`, `menus.hide()`); the real
    members of exactly the types it got wrong are the fact it needs."""
    names = []
    for line in problems:
        names += re.findall(r"on type '(\w+)'", line) + re.findall(r"\bnew\s+([A-Z]\w+)\s*\(", line)
        names += re.findall(r"Type '(\w+)'", line)
    names = list(dict.fromkeys(names))
    # `Property 'x' does not exist on type 'Readonly<{ readonly KEY: "a"; ... }>'`: a frozen constant map, found by its keys
    blob = " ".join(problems)
    consts = [c for c in constants_surface(units_dir) if any(f"readonly {k}" in blob for k in re.findall(r"\b([A-Z][A-Z0-9_]{2,})=", c)[:3])]
    if not names:
        return consts[:limit]
    out = list(consts)
    for l in api_surface(units_dir, limit_chars=60000):
        body = l.split("] ", 1)[-1]
        if any(body.startswith((f"{n}:", f"{n} (")) or body.startswith(f"interface {n} ") or body.startswith(f"function {n}(") for n in names):
            out.append(l)
    return out[:limit]


def missing_sibling_modules(units_dir: Path, limit: int = 4) -> List[Dict[str, Any]]:
    """Files a unit imports from its OWN folder but never wrote (`import './postprocess'` with no postprocess.ts).

    Returns [{unit, target, importers: {rel: [names]}, stars}] for the first `limit`. The units are written in chunks and
    a chunk can leave one module out; regenerating the whole unit moves the hole elsewhere, so the missing module is
    written on its own from what its importers expect of it (arena_world collision, enemy_waves gyroscope, scene_renderer postprocess)."""
    units_dir = Path(units_dir)
    files, unit_files = _scan(units_dir)
    found: Dict[str, Dict[str, Any]] = {}
    for rel in sorted(files):
        if not rel.endswith((".ts", ".tsx")):
            continue
        unit = files[rel]
        try:
            text = (units_dir / rel).read_text(encoding="utf-8", errors="replace")
        except Exception:
            continue
        specs = set(_IMPORT_RE.findall(text))
        for spec in specs:
            own = posixpath.normpath(posixpath.join(posixpath.dirname(rel), spec))
            if own.split("/", 1)[0] != unit:           # only imports that stay inside this unit
                continue
            if any(c in files for c in _candidates(own)):
                continue
            if own.endswith(_ASSET_EXT):
                continue
            stem = own.rsplit(".", 1)[0] if own.endswith(_SRC_EXT) else own
            target = stem + ".ts"
            d = found.setdefault(target, {"unit": unit, "target": target, "importers": {}, "stars": False})
            names: List[str] = []
            for blob, sp in _NAMED_RE.findall(text):
                if sp == spec:
                    names += [re.sub(r"^type\s+", "", n.strip()).split(" as ")[0].strip() for n in blob.split(",") if n.strip()]
            if re.search(r"""export\s*\*\s*from\s*['"]""" + re.escape(spec), text):
                d["stars"] = True
            d["importers"].setdefault(rel, [])
            d["importers"][rel] = sorted(set(d["importers"][rel]) | set(n for n in names if n))
    return list(found.values())[:limit]

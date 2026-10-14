"""Shared helpers for the synthetic integration-unit dataset: parse file blocks, list exports, and gate a generated integration unit.

The gate is the point. A candidate is kept only when every relative import resolves to a file that exists (a dependency unit's file or a
file the candidate itself writes) and every named import is really exported there. Nothing is kept on the model's say-so.
"""
from __future__ import annotations

import posixpath
import re

BLOCK = re.compile(r"^=== (.+?) ===\n", re.M)
EXPORT_DECL = re.compile(r"^export\s+(?:default\s+)?(?:declare\s+)?(?:abstract\s+)?(?:async\s+)?(class|function\*?|const|let|var|interface|type|enum)\s+(\w+)", re.M)
EXPORT_LIST = re.compile(r"^export\s*(?:type\s*)?\{([^}]*)\}", re.M)
EXPORT_DEFAULT = re.compile(r"^export\s+default\b", re.M)
IMPORT = re.compile(r"""^\s*import\s+(?P<what>[^'";]*?)\s*from\s*['"](?P<path>[^'"]+)['"]|^\s*import\s*['"](?P<side>[^'"]+)['"]""", re.M)
SKIP_PATHS = (".prosper.json",)
CODE_EXT = (".ts", ".tsx", ".js", ".jsx")


def parse_blocks(text: str) -> dict[str, str]:
    parts = BLOCK.split(text)
    out: dict[str, str] = {}
    for i in range(1, len(parts) - 1, 2):
        out[parts[i].strip()] = parts[i + 1].rstrip("\n") + "\n"
    return out


def exports_of(code: str) -> tuple[set[str], bool]:
    names = {m.group(2) for m in EXPORT_DECL.finditer(code)}
    for m in EXPORT_LIST.finditer(code):
        for part in m.group(1).split(","):
            part = part.strip()
            if part:
                names.add(part.split(" as ")[-1].strip())
    return names, bool(EXPORT_DEFAULT.search(code))


def export_lines(code: str, limit: int = 40) -> list[str]:
    out = []
    for line in code.splitlines():
        if line.startswith("export "):
            out.append(line.strip()[:170])
            if len(out) >= limit:
                break
    return out


def _resolve(frm: str, spec: str, files: dict[str, str]) -> str | None:
    base = posixpath.normpath(posixpath.join(posixpath.dirname(frm), spec))
    for cand in (base, base + ".ts", base + ".tsx", base + ".js", base + ".jsx", base + "/index.ts", base + "/index.js"):
        if cand in files:
            return cand
    return None


def _balanced(code: str) -> bool:
    depth = {"(": 0, "[": 0, "{": 0}
    close = {")": "(", "]": "[", "}": "{"}
    stripped = re.sub(r"//[^\n]*|/\*.*?\*/|'(?:\\.|[^'\\\n])*'|\"(?:\\.|[^\"\\\n])*\"|`(?:\\.|[^`\\])*`", "", code, flags=re.S)
    for ch in stripped:
        if ch in depth:
            depth[ch] += 1
        elif ch in close:
            depth[close[ch]] -= 1
            if depth[close[ch]] < 0:
                return False
    return all(v == 0 for v in depth.values())


UNIT = "integration_pass"


def gate(generated: str, dep_files: dict[str, str], require_entry: bool = True, units: list[str] | None = None, min_cover: float = 0.5) -> tuple[bool, list[str]]:
    """Return (ok, problems) for a generated integration unit written against the dependency files.

    Layout: every unit lives in its own folder, units/<unit>/<path>. dep_files is keyed "<unit>/<path>"; the integration unit's own
    blocks are keyed "integration_pass/<path>", so ../../board_renderer/systems/x from integration_pass/systems.ts reaches another unit.
    """
    raw = {p: c for p, c in parse_blocks(generated).items() if p not in SKIP_PATHS}
    blocks = {f"{UNIT}/{p}": c for p, c in raw.items()}
    problems: list[str] = []
    if not blocks:
        return False, ["no file blocks"]
    allfiles = {**dep_files, **blocks}
    for path, code in blocks.items():
        if path.endswith(CODE_EXT):
            if not _balanced(code):
                problems.append(f"unbalanced brackets: {path}")
            for m in IMPORT.finditer(code):
                spec = m.group("path")
                if not spec or not spec.startswith("."):
                    continue
                target = _resolve(path, spec, allfiles)
                if target is None:
                    problems.append(f"unresolved import {spec} in {path}")
                    continue
                what = m.group("what") or ""
                if not target.endswith(CODE_EXT):
                    continue
                have, has_default = exports_of(allfiles[target])
                braces = re.search(r"\{([^}]*)\}", what)
                for part in (braces.group(1).split(",") if braces else []):
                    name = part.strip().removeprefix("type ").split(" as ")[0].strip()
                    if name and name not in have:
                        problems.append(f"{path} imports {name} not exported by {target}")
                head = what.split("{")[0].strip().rstrip(",").strip()
                if head and not head.startswith("*") and head != "type" and not has_default:
                    problems.append(f"{path} default-imports {target} which has no default export")
    if units:
        used = set()
        for path, code in blocks.items():
            for m in IMPORT.finditer(code):
                spec = m.group("path") or ""
                used |= {u for u in units if f"/{u}/" in spec or spec.startswith(f"{u}/")}
        if len(used) < min_cover * len(units):
            problems.append(f"wires only {len(used)} of {len(units)} dependency units ({', '.join(sorted(set(units) - used)[:6])} missing)")
    if require_entry and not any(p.endswith(("main.ts", "main.js", "index.html")) for p in raw):
        problems.append("no entry file (main.ts / main.js / index.html)")
    return (not problems), problems

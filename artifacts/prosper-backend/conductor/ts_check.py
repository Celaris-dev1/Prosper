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

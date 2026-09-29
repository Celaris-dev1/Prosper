"""Deterministic repair of within-unit TS/JS named imports, run before L1's
import-integrity check.

Independently generated files in one unit often disagree on how a name is
exported, and the LLM patch loop keeps missing it (b3ffd2ac enemy_ai burned
three patch attempts and a park on "'EnemyBase' imported from './EnemyBase'
but not exported there"). When the right answer is mechanical, apply it:

  - the target declares the name at top level but does not export it
      -> add `export` to that declaration
  - the target default-exports a declaration of that name
      -> add a named `export { Name };` beside it
  - exactly one other file in the unit exports the name
      -> import it from that file instead

Anything else (the name exists nowhere) is left for the patch loop.
"""
from __future__ import annotations

import posixpath
import re
from pathlib import Path
from typing import Dict, List, Optional

_EXT = (".ts", ".tsx", ".js", ".mjs")
_IMPORT = re.compile(r"""import\s+(type\s+)?\{([^}]*)\}\s+from\s+(["'])(\.{1,2}/[^"']+)\3;?""")
_DECL = r"(?:abstract\s+)?(?:async\s+)?(?:class|function\*?|const|let|var|interface|type|enum)"


def _exports(name: str, src: str) -> bool:
    n = re.escape(name)
    # `export default class X` does not satisfy `import { X }` (esbuild rejects it).
    return bool(re.search(rf"\bexport\s+(?:declare\s+)?{_DECL}\s+{n}\b", src)
                or re.search(rf"\bexport\s*(?:type\s*)?\{{[^}}]*\b{n}\b[^}}]*\}}", src)
                or re.search(r"\bexport\s*\*\s*from\b", src))


def _resolve(unit_dir: Path, file_rel: str, spec: str) -> Optional[str]:
    cand = posixpath.normpath(posixpath.join(posixpath.dirname(file_rel), spec))
    for c in (cand, *(cand + e for e in _EXT), *(cand + "/index" + e for e in _EXT)):
        if not c.startswith("..") and (unit_dir / c).is_file():
            return c
    return None


def _rel_spec(from_rel: str, to_rel: str) -> str:
    r = posixpath.relpath(re.sub(r"\.(ts|tsx|js|mjs)$", "", to_rel), posixpath.dirname(from_rel) or ".")
    return r if r.startswith(".") else "./" + r


def fix_unit_imports(unit_dir: Path) -> List[str]:
    unit_dir = Path(unit_dir)
    files: Dict[str, str] = {}
    for p in unit_dir.rglob("*"):
        if p.is_file() and p.suffix in _EXT and "node_modules" not in p.parts and not p.name.endswith(".d.ts"):
            try:
                files[p.relative_to(unit_dir).as_posix()] = p.read_text(encoding="utf-8", errors="replace")
            except Exception:
                pass
    changes: List[str] = []
    dirty: set = set()
    for rel in sorted(files):
        src = files[rel]
        for m in list(_IMPORT.finditer(src)):
            type_only, clause, q, spec = m.group(1), m.group(2), m.group(3), m.group(4)
            target = _resolve(unit_dir, rel, spec)
            if not target or target not in files:
                continue
            keep, moved = [], {}
            for part in [x.strip() for x in clause.split(",") if x.strip()]:
                name = re.sub(r"^type\s+", "", part.split(" as ")[0].strip())
                tsrc = files[target]
                if _exports(name, tsrc):
                    keep.append(part)
                    continue
                n = re.escape(name)
                decl = re.search(rf"^(\s*)({_DECL}\s+{n}\b)", tsrc, re.M)
                if decl:
                    files[target] = tsrc[:decl.start(2)] + "export " + tsrc[decl.start(2):]
                    dirty.add(target)
                    changes.append(f"{target}: exported {name}")
                    keep.append(part)
                    continue
                if re.search(rf"\bexport\s+default\s+(?:abstract\s+)?(?:class|function\*?)\s+{n}\b", tsrc) \
                        or re.search(rf"\bexport\s+default\s+{n}\s*;", tsrc):
                    files[target] = tsrc.rstrip("\n") + f"\nexport {{ {name} }};\n"
                    dirty.add(target)
                    changes.append(f"{target}: added named export {name} beside its default export")
                    keep.append(part)
                    continue
                homes = [f for f, s in files.items() if f != target and f != rel and _exports(name, s)
                         and not re.search(r"\bexport\s*\*\s*from\b", s)]
                if len(homes) == 1:
                    moved.setdefault(homes[0], []).append(part)
                    changes.append(f"{rel}: import {name} from {homes[0]} (not {spec})")
                else:
                    keep.append(part)
            if not moved:
                continue
            tk = "type " if type_only else ""
            lines = [f"import {tk}{{ {', '.join(keep)} }} from {q}{spec}{q};"] if keep else []
            lines += [f"import {tk}{{ {', '.join(parts)} }} from {q}{_rel_spec(rel, home)}{q};"
                      for home, parts in moved.items()]
            src = src.replace(m.group(0), "\n".join(lines), 1)
            files[rel] = src
            dirty.add(rel)
    for rel in dirty:
        (unit_dir / rel).write_text(files[rel], encoding="utf-8")
    return changes

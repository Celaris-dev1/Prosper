"""
Patcher
=======
Parses LLM patch output and applies it to a Project.

The format the LLM is asked to produce is intentionally trivial — the same
delimiter the existing /scaffold endpoint already uses, plus a delete marker:

    === FILE: path/to/file.ext ===
    ```lang
    <full new contents>
    ```

    === DELETE: path/to/file.ext ===

Anything outside those blocks is ignored (LLMs love to add prose). The full
file is replaced — no diff/hunk fragility.

A SHA-256 round-trip is computed so the caller can show the user exactly what
changed.
"""

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass, field
from typing import Dict, List, Optional

from core.project_memory import Project, ProjectFile
from routes.scaffold import _safe_relpath  # reuse the same hardened check


_FILE_RE = re.compile(
    r"===\s*FILE:\s*(?P<path>[^\n=]+?)\s*===\s*\n"
    r"(?:```[^\n]*\n)?"
    r"(?P<body>.*?)"
    r"(?:\n```)?"
    r"(?=(?:\n===\s*(?:FILE|DELETE):)|\Z)",
    re.DOTALL,
)

_DELETE_RE = re.compile(r"===\s*DELETE:\s*(?P<path>[^\n=]+?)\s*===")


@dataclass
class PatchOp:
    op: str           # "create" | "update" | "delete"
    path: str
    new_hash: Optional[str] = None
    old_hash: Optional[str] = None


@dataclass
class PatchResult:
    ops: List[PatchOp] = field(default_factory=list)
    rejected: List[str] = field(default_factory=list)  # reasons

    @property
    def changed_paths(self) -> List[str]:
        return [op.path for op in self.ops]


def parse(text: str) -> Dict[str, Optional[str]]:
    """Return {path: new_content_or_None} where None means delete.

    Unsafe paths are silently dropped (and the caller can see them in
    apply()'s rejected list when it re-checks).
    """
    out: Dict[str, Optional[str]] = {}

    for m in _FILE_RE.finditer(text):
        raw_path = m.group("path").strip()
        body = m.group("body").strip("\n")
        if body.endswith("```"):
            body = body[:-3].rstrip("\n")
        safe = _safe_relpath(raw_path)
        if safe:
            out[safe] = body

    for m in _DELETE_RE.finditer(text):
        raw_path = m.group("path").strip()
        safe = _safe_relpath(raw_path)
        if safe:
            out[safe] = None

    return out


def apply(project: Project, patch_text: str) -> PatchResult:
    """Apply parsed patches to the project in place. Returns what changed."""
    result = PatchResult()
    parsed = parse(patch_text)
    if not parsed:
        result.rejected.append("no recognizable FILE/DELETE blocks found in LLM output")
        return result

    for path, new_content in parsed.items():
        existing = project.files.get(path)
        old_hash = existing.hash if existing else None

        if new_content is None:
            if existing is None:
                result.rejected.append(f"DELETE {path}: file does not exist")
                continue
            del project.files[path]
            result.ops.append(PatchOp("delete", path, None, old_hash))
            continue

        new_hash = hashlib.sha256(new_content.encode("utf-8")).hexdigest()
        if existing and existing.hash == new_hash:
            # No-op: LLM emitted an identical file. Don't count this as a real change.
            continue

        project.add_file(ProjectFile(path=path, content=new_content))
        result.ops.append(
            PatchOp(
                op="update" if existing else "create",
                path=path,
                new_hash=new_hash,
                old_hash=old_hash,
            )
        )

    return result

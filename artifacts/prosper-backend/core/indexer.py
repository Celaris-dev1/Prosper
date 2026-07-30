"""
Codebase Indexer
================
Turns the current state of a Project into something an LLM can reason about
without going blind.

The single goal here is to ground the model: every patch round, we hand it a
fresh "this is what the workspace looks like *right now*" snapshot so it stops
inventing files that don't exist or contradicting code it wrote 30 seconds ago.

Two views are produced:

* `tree(project)`   — a compact directory listing, sorted, with sizes.
* `dump(project)`   — file contents, optionally truncated, with budget control.

Truncation is deterministic and clearly marked so the LLM knows when it is
seeing only a slice of a file.
"""

from __future__ import annotations

import os
from typing import Dict, Iterable, List, Optional

from core.project_memory import Project, ProjectFile


# Conservative defaults so we never blow past the model's context window.
DEFAULT_MAX_FILES = 40
DEFAULT_MAX_BYTES_PER_FILE = 6_000
DEFAULT_TOTAL_BUDGET = 90_000  # rough char budget for the whole dump

# Files we never want in the prompt (lockfiles, binaries, etc.).
_SKIP_BASENAMES = {
    "package-lock.json",
    "yarn.lock",
    "pnpm-lock.yaml",
    "poetry.lock",
    "Pipfile.lock",
    ".DS_Store",
}
_SKIP_DIR_PARTS = {
    "node_modules",
    ".git",
    ".venv",
    "venv",
    "__pycache__",
    "dist",
    "build",
    ".next",
}
_BINARY_EXTS = {
    ".png", ".jpg", ".jpeg", ".gif", ".webp", ".ico",
    ".pdf", ".zip", ".tar", ".gz", ".7z",
    ".woff", ".woff2", ".ttf", ".otf",
    ".mp3", ".mp4", ".mov", ".wav",
}


def _looks_binary(path: str) -> bool:
    return os.path.splitext(path)[1].lower() in _BINARY_EXTS


def _path_skipped(path: str) -> bool:
    parts = path.replace("\\", "/").split("/")
    if any(p in _SKIP_DIR_PARTS for p in parts):
        return True
    if parts and parts[-1] in _SKIP_BASENAMES:
        return True
    return _looks_binary(path)


def _sorted_files(project: Project) -> List[ProjectFile]:
    """Stable ordering: shallowest first, then alphabetical."""
    items = list(project.files.values())
    items.sort(key=lambda f: (f.path.count("/"), f.path.lower()))
    return items


def tree(project: Project) -> str:
    """A short directory listing of every project file with its size."""
    lines: List[str] = []
    for f in _sorted_files(project):
        marker = "  (skipped in dump)" if _path_skipped(f.path) else ""
        lines.append(f"{f.path}  [{len(f.content)} chars]{marker}")
    if not lines:
        return "(empty workspace)"
    return "\n".join(lines)


def _truncate(content: str, limit: int) -> str:
    if len(content) <= limit:
        return content
    head = content[: int(limit * 0.7)]
    tail = content[-int(limit * 0.2) :]
    return (
        head
        + "\n\n... [TRUNCATED — file is "
        + str(len(content))
        + " chars, showing head + tail] ...\n\n"
        + tail
    )


def dump(
    project: Project,
    *,
    max_files: int = DEFAULT_MAX_FILES,
    max_bytes_per_file: int = DEFAULT_MAX_BYTES_PER_FILE,
    total_budget: int = DEFAULT_TOTAL_BUDGET,
    only: Optional[Iterable[str]] = None,
) -> str:
    """Render project files as a single LLM-friendly string.

    `only` may be a set of paths to focus on (used during patch rounds when we
    want the model to stare at the failing files instead of the whole tree).
    """
    only_set = set(only) if only is not None else None
    chunks: List[str] = []
    used = 0
    shown = 0

    for f in _sorted_files(project):
        if shown >= max_files:
            chunks.append(f"... [{len(project.files) - shown} more files omitted; ask if you need them]")
            break
        if only_set is not None and f.path not in only_set:
            continue
        if _path_skipped(f.path):
            continue

        body = _truncate(f.content, max_bytes_per_file)
        block = f"=== FILE: {f.path} ===\n{body}\n"
        if used + len(block) > total_budget:
            chunks.append("... [byte budget exhausted; remaining files omitted]")
            break
        chunks.append(block)
        used += len(block)
        shown += 1

    if not chunks:
        return "(no files yet)"
    return "\n".join(chunks)


def detect_language(project: Project) -> str:
    """Best-effort guess at the dominant language. Drives verifier choice."""
    counts: Dict[str, int] = {}
    for path in project.files:
        ext = os.path.splitext(path)[1].lower()
        counts[ext] = counts.get(ext, 0) + 1
    py = counts.get(".py", 0)
    js = counts.get(".js", 0) + counts.get(".mjs", 0) + counts.get(".cjs", 0)
    ts = counts.get(".ts", 0) + counts.get(".tsx", 0)
    jsx = counts.get(".jsx", 0)
    if py and py >= max(js, ts, jsx):
        return "python"
    if (js + ts + jsx) > 0:
        return "node"
    return "unknown"


def detect_entrypoint(project: Project) -> Optional[str]:
    """Try to figure out the file the verifier should try to run."""
    candidates_py = ["main.py", "app.py", "server.py", "run.py", "src/main.py", "src/app.py"]
    candidates_js = ["index.js", "server.js", "app.js", "src/index.js", "src/server.js"]
    for c in candidates_py + candidates_js:
        if c in project.files:
            return c
    # Fallback: any *.py or *.js at the root.
    for p in sorted(project.files):
        if "/" not in p and p.endswith((".py", ".js")):
            return p
    return None

"""What changed in a pack, version by version, for the store listing.

Read from git: the commits that touched the pack's folder, each with the version the pack had at that commit, grouped by version (newest
first). No git history (an exported tree, a source download) gives an empty list, never an error.
"""
from __future__ import annotations

import json
import subprocess
from pathlib import Path
from typing import Any, Dict, List, Optional


def _git(repo: Path, *args: str) -> Optional[str]:
    try:
        r = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, timeout=30)
    except (OSError, subprocess.TimeoutExpired):
        return None
    return r.stdout if r.returncode == 0 else None


def for_pack(pack_dir: Path, limit: int = 8, commits: int = 60) -> List[Dict[str, Any]]:
    """[{version, at, summary, changes}] newest version first; ``changes`` is how many commits made that version."""
    pack_dir = Path(pack_dir).resolve()
    top = _git(pack_dir, "rev-parse", "--show-toplevel")
    if not top:
        return []
    repo = Path(top.strip())
    rel = pack_dir.relative_to(repo).as_posix()
    log = _git(repo, "log", f"-n{commits}", "--format=%H%x1f%ct%x1f%s", "--", rel)
    if not log:
        return []
    out: List[Dict[str, Any]] = []
    for line in log.splitlines():
        try:
            h, ts, subject = line.split("\x1f", 2)
        except ValueError:
            continue
        raw = _git(repo, "show", f"{h}:{rel}/pack.json")
        try:
            version = json.loads(raw)["version"] if raw else None
        except (ValueError, KeyError, TypeError):
            version = None
        if version is None:
            continue
        if out and out[-1]["version"] == version:      # several commits at one version: keep the newest subject, count the rest
            out[-1]["changes"] += 1
            continue
        out.append({"version": version, "at": int(ts), "summary": subject.strip()[:160], "changes": 1})
        if len(out) >= limit:
            break
    return out

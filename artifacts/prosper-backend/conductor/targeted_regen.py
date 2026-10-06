"""Regenerate only the offending files of a unit, keep the rest.

A regen used to throw away the whole unit and re-emit every file, so one dead-stub scene cost the files that
were fine, and a fresh file could break what had worked. The failure notes name the files at fault
(`scenes/GameScene.ts: DEAD STUB: ...`); on a regen the builder now writes only those files from the new
generation and keeps every other file the unit already had. No named file on disk (an empty build, a unit that
never wrote anything) means a full regeneration, as before.
"""
from __future__ import annotations

import os
import re
from pathlib import Path
from typing import Dict, List, Optional, Tuple

_PATH = re.compile(r"(?<![\w./@-])((?:[\w@-]+/)*[\w@-]+\.(?:tsx?|jsx?|mjs|gd|lua|cs))\b")
# Units whose files are generated or assembled by code, not written file by file.
SKIP_UNITS = ("integration_pass", "asset_manifest", "asset_system", "asset_preloader")

_NAMED: Dict[Tuple[str, str], List[str]] = {}


def enabled(unit_id: str) -> bool:
    skip = tuple(s for s in os.environ.get("PROSPER_TARGETED_REGEN_SKIP", ",".join(SKIP_UNITS)).split(",") if s)
    return os.environ.get("PROSPER_TARGETED_REGEN", "1") != "0" and unit_id not in skip


def record(pid: str, unit: str, notes: str) -> List[str]:
    """Remember the file paths a failure's notes name (the newest failure replaces the last)."""
    seen: List[str] = []
    for m in _PATH.finditer(notes or ""):
        if m.group(1) not in seen:
            seen.append(m.group(1))
    _NAMED[(pid, unit)] = seen
    return seen


def clear(pid: str, unit: str) -> None:
    _NAMED.pop((pid, unit), None)


def blamed(pid: str, unit: str, unit_dir: Path) -> List[str]:
    """Paths relative to unit_dir of the named files that exist there."""
    out: List[str] = []
    for rel in _NAMED.get((pid, unit), []):
        parts = rel.split("/")
        for start in range(len(parts)):                   # "unit/scenes/A.ts" and "scenes/A.ts" both resolve
            cand = "/".join(parts[start:])
            if (Path(unit_dir) / cand).is_file():
                if cand not in out:
                    out.append(cand)
                break
    return out


def apply(pid: str, unit: str, unit_dir: Path, gen: List[Tuple[str, str]]) -> Optional[Tuple[List[Tuple[str, str]], List[str]]]:
    """For a regen with named files on disk: (generation reduced to the named files plus files the unit did not have,
    paths of the existing files to keep). None means regenerate everything."""
    if not enabled(unit):
        return None
    bad = set(blamed(pid, unit, unit_dir))
    if not bad:
        return None
    on_disk = {p.relative_to(unit_dir).as_posix() for p in Path(unit_dir).rglob("*") if p.is_file()}
    rewritten = [(r, b) for r, b in gen if r in bad or r not in on_disk]
    if not any(r in bad for r, _ in rewritten):
        return None                                       # the new generation did not re-emit the broken file: do not keep it as is
    keep = sorted(r for r in on_disk if r not in {x for x, _ in rewritten} and r != ".prosper.json")
    return rewritten, keep

"""Locate engine/tool binaries that L1/L2/L3 verifiers invoke as subprocesses.

Binary names differ across installs (e.g. ``godot`` vs ``godot4``) and the
executable may live in a user bin dir (``~/bin``) that a server process's
PATH does not include. Search order:

1. ``GODOT_BIN`` env override (absolute path, used verbatim)
2. ``shutil.which`` on ``godot4`` then ``godot`` (honours PATH)
3. Known user install locations regardless of PATH:
   ``~/bin/godot4``, ``~/bin/godot``
"""
from __future__ import annotations

import os
import shutil
from pathlib import Path


def _user_bin_candidates() -> list[Path]:
    candidates: list[Path] = []
    try:
        home = Path.home()
    except Exception:
        return candidates
    for name in ("godot4", "godot"):
        candidates.append(home / "bin" / name)
    return candidates


def _usable(path: str) -> bool:
    """True if `path` is an existing executable file."""
    try:
        return Path(path).is_file() and os.access(path, os.X_OK)
    except Exception:
        return False


def find_godot_binary() -> str | None:
    """Return a usable Godot executable path, or None if none can be found.

    A stale ``GODOT_BIN`` that points at a missing/non-executable file is
    ignored so a bad env override can never mask local discovery.
    """
    env = os.getenv("GODOT_BIN", "").strip()
    if env and _usable(env):
        return env

    for name in ("godot4", "godot"):
        path = shutil.which(name)
        if path and _usable(path):
            return path

    for candidate in _user_bin_candidates():
        if _usable(str(candidate)):
            return str(candidate)

    return None

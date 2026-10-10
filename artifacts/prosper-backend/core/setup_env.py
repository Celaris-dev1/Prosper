"""Read and write the backend's .env without losing what is already in it.

The old wizard replaced the whole file. This one changes only the keys it is given, keeps every other line (comments included), backs the
previous file up with a timestamp, writes the new file with owner-only permissions, and applies the change to the running process so the
user does not have to restart anything.
"""
from __future__ import annotations

import os
import re
import shutil
import time
from pathlib import Path
from typing import Dict, Iterable

ENV_PATH = Path(os.getenv("PROSPER_ENV_FILE") or (Path(__file__).resolve().parents[1] / ".env"))
_LINE = re.compile(r"^\s*(?:export\s+)?([A-Za-z_][A-Za-z0-9_]*)\s*=")
_SAFE_VALUE = re.compile(r"^[^\r\n\x00]*$")


def _quote(v: str) -> str:
    return '"' + v.replace("\\", "\\\\").replace('"', '\\"') + '"'


def read_env(path: Path = ENV_PATH) -> Dict[str, str]:
    out: Dict[str, str] = {}
    try:
        for line in path.read_text().splitlines():
            m = _LINE.match(line)
            if m:
                v = line.split("=", 1)[1].strip()
                if len(v) >= 2 and v[0] == v[-1] and v[0] in "\"'":
                    v = v[1:-1].replace('\\"', '"').replace("\\\\", "\\")
                out[m.group(1)] = v
    except FileNotFoundError:
        pass
    return out


def write_env(updates: Dict[str, str], path: Path = ENV_PATH, apply_to_process: bool = True) -> Path:
    """Set or replace the given keys. Raises ValueError on a value that could break the file (newline, NUL)."""
    for k, v in updates.items():
        if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", k):
            raise ValueError(f"bad variable name: {k!r}")
        if not _SAFE_VALUE.match(str(v)):
            raise ValueError(f"bad value for {k}")
    path.parent.mkdir(parents=True, exist_ok=True)
    lines = path.read_text().splitlines() if path.exists() else ["# Written by the Prosper setup page. Edit through the setup page or here."]
    if path.exists():
        shutil.copy2(path, path.with_name(f".env.bak.{int(time.time())}"))
    pending = dict(updates)
    for i, line in enumerate(lines):
        m = _LINE.match(line)
        if m and m.group(1) in pending:
            lines[i] = f"{m.group(1)}={_quote(str(pending.pop(m.group(1))))}"
    for k, v in pending.items():
        lines.append(f"{k}={_quote(str(v))}")
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text("\n".join(lines) + "\n")
    try:
        os.chmod(tmp, 0o600)
    except OSError:
        pass                                              # Windows has no POSIX modes; the file sits in the user's own folder
    os.replace(tmp, path)
    if apply_to_process:
        for k, v in updates.items():
            os.environ[k] = str(v)
    return path


def forget(keys: Iterable[str], path: Path = ENV_PATH) -> None:
    keys = set(keys)
    if not path.exists():
        return
    kept = [l for l in path.read_text().splitlines() if not ((m := _LINE.match(l)) and m.group(1) in keys)]
    path.write_text("\n".join(kept) + "\n")
    for k in keys:
        os.environ.pop(k, None)

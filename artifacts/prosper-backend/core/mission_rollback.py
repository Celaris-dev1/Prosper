"""
Mission Rollback — Phase 5: MASTER Coordination
================================================
Takes a snapshot of workspace file hashes before a foreman job starts.
On rollback, restores files to their pre-job state using atomic rename.
"""
from __future__ import annotations
import hashlib
import json
import os
from core.paths import DATA_ROOT
import shutil
import time
from pathlib import Path
from typing import Optional

_SNAPSHOT_DIR = Path(os.getenv("PROSPER_WORKSPACE_DIR", DATA_ROOT)) / "rollback_snapshots"
_WORKSPACE    = Path(os.getenv("PROSPER_PROJECT_DIR", "/workspace"))


def _hash_file(path: Path) -> str:
    h = hashlib.sha256()
    try:
        with open(path, "rb") as f:
            for chunk in iter(lambda: f.read(65536), b""):
                h.update(chunk)
    except OSError:
        return ""
    return h.hexdigest()


def take_snapshot(job_id: str) -> str:
    """Snapshot all files in the workspace. Returns snapshot_id."""
    snap_id = f"{job_id}_{int(time.time())}"
    snap_dir = _SNAPSHOT_DIR / snap_id
    snap_dir.mkdir(parents=True, exist_ok=True)

    manifest: dict[str, str] = {}   # rel_path → hash
    for path in _WORKSPACE.rglob("*"):
        if path.is_file() and ".git" not in path.parts:
            rel = str(path.relative_to(_WORKSPACE))
            manifest[rel] = _hash_file(path)
            # Copy file into snapshot
            dest = snap_dir / rel
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(path, dest)

    (snap_dir / "manifest.json").write_text(json.dumps(manifest))
    return snap_id


def rollback(snapshot_id: str) -> dict:
    """Restore workspace from snapshot. Returns {restored, removed, errors}."""
    snap_dir = _SNAPSHOT_DIR / snapshot_id
    if not snap_dir.exists():
        raise FileNotFoundError(f"Snapshot {snapshot_id} not found")

    manifest: dict[str, str] = json.loads((snap_dir / "manifest.json").read_text())
    restored, removed, errors = 0, 0, []

    # Restore snapshotted files
    for rel, _hash in manifest.items():
        src  = snap_dir / rel
        dest = _WORKSPACE / rel
        try:
            dest.parent.mkdir(parents=True, exist_ok=True)
            tmp = dest.with_suffix(dest.suffix + ".rollback_tmp")
            shutil.copy2(src, tmp)
            tmp.replace(dest)
            restored += 1
        except Exception as e:
            errors.append(f"restore {rel}: {e}")

    # Remove files that didn't exist before the snapshot
    for path in _WORKSPACE.rglob("*"):
        if path.is_file() and ".git" not in path.parts:
            rel = str(path.relative_to(_WORKSPACE))
            if rel not in manifest:
                try:
                    path.unlink()
                    removed += 1
                except Exception as e:
                    errors.append(f"remove {rel}: {e}")

    return {"restored": restored, "removed": removed, "errors": errors}


def list_snapshots() -> list[dict]:
    if not _SNAPSHOT_DIR.exists():
        return []
    snaps = []
    for d in sorted(_SNAPSHOT_DIR.iterdir()):
        if d.is_dir():
            manifest_path = d / "manifest.json"
            file_count = len(json.loads(manifest_path.read_text())) if manifest_path.exists() else 0
            snaps.append({"snapshot_id": d.name, "files": file_count})
    return snaps


def delete_snapshot(snapshot_id: str) -> None:
    snap_dir = _SNAPSHOT_DIR / snapshot_id
    if snap_dir.exists():
        shutil.rmtree(snap_dir)

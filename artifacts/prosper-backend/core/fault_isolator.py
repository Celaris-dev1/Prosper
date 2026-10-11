"""
Fault Isolator — Phase 5: MASTER Coordination
===============================================
Each worker writes to a per-job staging directory before being merged
into the main project. If a worker crashes mid-write, its staging dir is
marked FAILED and excluded from the merge step. The merger never sees
partial output.
"""
from __future__ import annotations
import json
import os
from core.paths import DATA_ROOT
import shutil
import time
from pathlib import Path
from typing import Optional

_STAGING_ROOT = Path(os.getenv("PROSPER_WORKSPACE_DIR", DATA_ROOT)) / "staging"


class WorkerStage:
    """Context manager for isolated worker output."""

    def __init__(self, job_id: str, worker_name: str):
        self.job_id      = job_id
        self.worker_name = worker_name
        self.stage_dir   = _STAGING_ROOT / job_id / worker_name
        self._meta_path  = self.stage_dir / ".stage_meta.json"

    def __enter__(self):
        self.stage_dir.mkdir(parents=True, exist_ok=True)
        self._write_meta("running")
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        if exc_type is not None:
            self._write_meta("failed", error=str(exc_val))
        else:
            self._write_meta("success")
        return False   # don't suppress exceptions

    def _write_meta(self, status: str, error: str = "") -> None:
        self._meta_path.write_text(json.dumps({
            "job_id": self.job_id,
            "worker": self.worker_name,
            "status": status,
            "error": error,
            "ts": time.time(),
        }))

    def write_file(self, rel_path: str, content: str | bytes) -> Path:
        dest = self.stage_dir / rel_path
        dest.parent.mkdir(parents=True, exist_ok=True)
        if isinstance(content, str):
            dest.write_text(content, encoding="utf-8")
        else:
            dest.write_bytes(content)
        return dest


def get_stage_status(job_id: str, worker_name: str) -> str:
    meta_path = _STAGING_ROOT / job_id / worker_name / ".stage_meta.json"
    if not meta_path.exists():
        return "missing"
    try:
        return json.loads(meta_path.read_text()).get("status", "unknown")
    except Exception:
        return "corrupt"


def merge_successful_stages(job_id: str, target_dir: Path) -> dict:
    """Merge only SUCCESSFUL worker stages into target_dir. Returns stats."""
    job_dir = _STAGING_ROOT / job_id
    if not job_dir.exists():
        return {"merged": 0, "skipped": 0, "files": 0}

    merged, skipped, files = 0, 0, 0
    for worker_dir in job_dir.iterdir():
        if not worker_dir.is_dir():
            continue
        status = get_stage_status(job_id, worker_dir.name)
        if status != "success":
            skipped += 1
            continue
        for src in worker_dir.rglob("*"):
            if src.is_file() and src.name != ".stage_meta.json":
                rel = src.relative_to(worker_dir)
                dest = target_dir / rel
                dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(src, dest)
                files += 1
        merged += 1

    return {"merged": merged, "skipped": skipped, "files": files}


def cleanup_job_staging(job_id: str) -> None:
    job_dir = _STAGING_ROOT / job_id
    if job_dir.exists():
        shutil.rmtree(job_dir)

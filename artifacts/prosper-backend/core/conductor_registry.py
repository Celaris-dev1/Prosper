"""
core/conductor_registry.py
==========================
Conductor Conflict Registry — detects simultaneous duplicate-concept builds.
"""
from __future__ import annotations

import hashlib
import threading
from typing import Dict, Optional

from core.gdd_parser import GDDBuildSpec


# Global state for tracking active jobs by their signature.
_ACTIVE_JOBS: Dict[str, str] = {}  # signature -> job_id
_LOCK = threading.RLock()


def _compute_signature(spec: GDDBuildSpec) -> str:
    """
    Compute a unique signature for the game concept based on the spec.
    For simplicity, we use the title and genre.
    """
    # We'll use a hash of the title and genre to avoid too long strings.
    key = f"{spec.title.strip().lower()}:{spec.genre.strip().lower()}"
    return hashlib.sha256(key.encode()).hexdigest()


def register_job(spec: GDDBuildSpec, job_id: str) -> None:
    """
    Register a job as being in progress for its concept signature.
    """
    signature = _compute_signature(spec)
    with _LOCK:
        _ACTIVE_JOBS[signature] = job_id


def unregister_job(spec: GDDBuildSpec, job_id: str) -> None:
    """
    Unregister a job when it's done (or failed).
    """
    signature = _compute_signature(spec)
    with _LOCK:
        # Only remove if the job_id matches the one we have recorded.
        if _ACTIVE_JOBS.get(signature) == job_id:
            del _ACTIVE_JOBS[signature]


def check_for_conflicts(spec: GDDBuildSpec, current_job_id: str) -> Optional[str]:
    """
    Check if there is another job with the same concept signature that is currently active.
    Returns the conflicting job_id if found, otherwise None.
    """
    signature = _compute_signature(spec)
    with _LOCK:
        existing_job_id = _ACTIVE_JOBS.get(signature)
        if existing_job_id is not None and existing_job_id != current_job_id:
            return existing_job_id
    return None
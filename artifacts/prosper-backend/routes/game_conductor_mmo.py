"""
routes/game_conductor_mmo.py
=============================
Parallel MMO Conductor — orchestrates all game-generation subsystems concurrently.
Each subsystem (backend, godot, ui, balance, economy) runs as a parallel asyncio task.
Jobs are tracked in memory by job_id; completed ZIPs are streamed for download.

Endpoints:
  POST   /game/mmo-conductor/start            — start a new build job
  GET    /game/mmo-conductor/{job_id}/status  — poll build status
  GET    /game/mmo-conductor/{job_id}/download — download the generated ZIP
  GET    /game/mmo-conductor/jobs             — list all jobs
  DELETE /game/mmo-conductor/{job_id}         — cancel/delete job
"""
from __future__ import annotations

import asyncio
import io
import logging
import time
import uuid
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, BackgroundTasks, HTTPException, status
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from core.gdd_parser import GDDBuildSpec, parse_gdd
from core.game_genre_profile import profile_from_gdd
from core.mmo_backend_generator import generate_backend
from core.game_ui_architect import plan_ui_architecture
from core.godot_generator import generate_godot_project
from core.game_balance_validator import validate_balance
from core.economy_simulator import simulate_economy
from core.game_stitcher_mmo import stitch_project
from core.asset_router import AssetFetchResult, AssetResult, fetch_assets_for_spec
from core.gdd_context import load_gdd_context
from conductor.conflict_check import run_conflict_checks, ConflictReport

logger = logging.getLogger("prosper.mmo_conductor")

router = APIRouter(prefix="/game/mmo-conductor", tags=["Game Dev — Conductor"])


# ── Job state machine ──────────────────────────────────────────────────────────

class JobStatus(str, Enum):
    PENDING   = "pending"
    PARSING   = "parsing"
    RUNNING   = "running"
    STITCHING = "stitching"
    DONE      = "done"
    FAILED    = "failed"
    CANCELLED = "cancelled"


@dataclass
class SystemResult:
    name: str
    status: str = "pending"     # pending | running | done | failed | skipped
    started_at: Optional[float] = None
    finished_at: Optional[float] = None
    error: Optional[str] = None

    @property
    def duration_s(self) -> Optional[float]:
        if self.started_at and self.finished_at:
            return round(self.finished_at - self.started_at, 2)
        return None

    def to_dict(self) -> dict:
        return {
            "name": self.name,
            "status": self.status,
            "duration_s": self.duration_s,
            "error": self.error,
        }


@dataclass
class BuildJob:
    job_id: str
    gdd_text: str
    options: dict
    status: JobStatus = JobStatus.PENDING
    created_at: float = field(default_factory=time.time)
    started_at: Optional[float] = None
    finished_at: Optional[float] = None
    error: Optional[str] = None

    spec: Optional[GDDBuildSpec] = None
    systems: Dict[str, SystemResult] = field(default_factory=dict)
    zip_bytes: Optional[bytes] = None
    zip_filename: Optional[str] = None
    manifest: Optional[dict] = None
    conflict_report: Optional[dict] = None

    def elapsed_s(self) -> float:
        if self.started_at:
            end = self.finished_at or time.time()
            return round(end - self.started_at, 2)
        return 0.0

    def to_status_dict(self) -> dict:
        return {
            "job_id": self.job_id,
            "status": self.status,
            "elapsed_s": self.elapsed_s(),
            "created_at": self.created_at,
            "started_at": self.started_at,
            "finished_at": self.finished_at,
            "error": self.error,
            "genre": self.spec.genre if self.spec else None,
            "title": self.spec.title if self.spec else None,
            "systems": {k: v.to_dict() for k, v in self.systems.items()},
            "zip_ready": self.zip_bytes is not None,
            "zip_size_kb": round(len(self.zip_bytes) / 1024, 1) if self.zip_bytes else None,
            "manifest_roots": list(self.manifest.keys()) if self.manifest else [],
        }


# ── In-memory + SQLite job store ──────────────────────────────────────────────

_JOBS: Dict[str, BuildJob] = {}
_MAX_JOBS = 50

import sqlite3 as _sqlite3
import os as _os
from core.paths import DATA_ROOT
from pathlib import Path as _Path
from threading import Lock as _mmo_lock_cls
_mmo_db_lock = _mmo_lock_cls()
_MMO_DB_PATH = _Path(_os.getenv("PROSPER_WORKSPACE_DIR", DATA_ROOT)) / "mmo_conductor_jobs.db"


def _init_mmo_db() -> None:
    _MMO_DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    with _mmo_db_lock:
        con = _sqlite3.connect(str(_MMO_DB_PATH))
        con.execute("""
            CREATE TABLE IF NOT EXISTS mmo_jobs (
                job_id     TEXT PRIMARY KEY,
                status     TEXT,
                snapshot   TEXT,
                created_at REAL,
                updated_at REAL
            )
        """)
        con.commit()
        con.close()


def _persist_mmo_job(job: BuildJob) -> None:
    """Persist MMO job snapshot to SQLite. Best-effort — never raises."""
    try:
        import json as _json
        snap = {
            "job_id":      job.job_id,
            "status":      job.status,
            "created_at":  job.created_at,
            "started_at":  job.started_at,
            "finished_at": job.finished_at,
            "error":       job.error,
            "systems":     {k: v.to_dict() for k, v in job.systems.items()},
            "gdd_text":    job.gdd_text[:500],  # truncate for DB
            "options":     job.options,
        }
        with _mmo_db_lock:
            con = _sqlite3.connect(str(_MMO_DB_PATH))
            con.execute("""
                INSERT OR REPLACE INTO mmo_jobs
                  (job_id, status, snapshot, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?)
            """, (
                job.job_id, str(job.status),
                _json.dumps(snap, default=str),
                job.created_at, time.time(),
            ))
            con.commit()
            con.close()
    except Exception:
        pass


try:
    _init_mmo_db()
except Exception as _mmo_init_e:
    logger.warning(f"[MMO-Conductor] SQLite init warning: {_mmo_init_e}")


def _prune_jobs():
    """Evict oldest completed jobs when limit hit."""
    if len(_JOBS) >= _MAX_JOBS:
        done_jobs = [j for j in _JOBS.values() if j.status in (JobStatus.DONE, JobStatus.FAILED)]
        done_jobs.sort(key=lambda j: j.created_at)
        for old in done_jobs[:10]:
            del _JOBS[old.job_id]


import concurrent.futures
import inspect

async def _run_build(job: BuildJob):
    job.status = JobStatus.PARSING
    job.started_at = time.time()
    _persist_mmo_job(job)

    # ── Phase 1: Parse GDD ────────────────────────────────────────────────────
    try:
        gdd_context = load_gdd_context(job.options.get("gdd_id"))
        if gdd_context:
            job.gdd_text = gdd_context + "\n\n=== USER PROMPT ===\n\n" + job.gdd_text
            logger.info("job=%s injected GDD context (%d chars)", job.job_id, len(gdd_context))

        # Use the synchronous wrapper to avoid coroutine in run_in_executor error
        from core.gdd_parser import parse_gdd_sync
        from core.conductor_registry import check_for_conflicts, register_job
        spec = parse_gdd_sync(job.gdd_text, job.options.get("filename", "gdd.txt"))
        job.spec = spec
        logger.info("job=%s parsed: title=%s genre=%s", job.job_id, spec.title, spec.genre)

        # Check for concurrent duplicate-concept builds
        conflicting_job_id = check_for_conflicts(spec, job.job_id)
        if conflicting_job_id is not None:
            job.status = JobStatus.FAILED
            job.error = f"Duplicate concept build detected: job {conflicting_job_id} is already processing this concept"
            job.finished_at = time.time()
            _persist_mmo_job(job)
            logger.warning("job=%s rejected due to conflict with job %s", job.job_id, conflicting_job_id)
            return

        # Register this job as active for its concept
        register_job(spec, job.job_id)
    except Exception as e:
        job.status = JobStatus.FAILED
        job.error = f"GDD parse failed: {e}"
        job.finished_at = time.time()
        _persist_mmo_job(job)
        logger.exception("job=%s parse failed", job.job_id)
        return

    opts = job.options
    spec = job.spec

# Phase 2: All systems in parallel
    job.status = JobStatus.RUNNING
    _persist_mmo_job(job)

    import concurrent.futures
    import inspect

    # Create a thread pool executor for CPU-bound sync functions
    executor = concurrent.futures.ThreadPoolExecutor(max_workers=6)

    systems_to_run = []

    if opts.get("generate_backend", True):
        job.systems["backend"] = SystemResult("backend")
        systems_to_run.append(("backend", lambda: generate_backend(spec)))

    if opts.get("generate_ui", True):
        job.systems["ui"] = SystemResult("ui")
        systems_to_run.append(("ui", lambda: plan_ui_architecture(spec)))

    if opts.get("generate_godot", True):
        job.systems["godot"] = SystemResult("godot")
        systems_to_run.append(("godot", lambda: generate_godot_project(spec)))

    if opts.get("run_balance", True):
        job.systems["balance"] = SystemResult("balance")
        sims = opts.get("balance_simulations", 200)
        systems_to_run.append(("balance", lambda: validate_balance(spec, sims)))

    if opts.get("run_economy", True):
        job.systems["economy"] = SystemResult("economy")
        days = opts.get("economy_days", 90)
        players = opts.get("economy_players", 300)
        systems_to_run.append(("economy", lambda: simulate_economy(spec, days, players)))

    if opts.get("generate_assets", True):
        job.systems["assets"] = SystemResult("assets")
        systems_to_run.append(("assets", fetch_assets_for_spec(spec)))

    # Separate sync and async systems
    sync_systems = [(name, coro) for name, coro in systems_to_run if name != "assets"]
    async_systems = [(name, coro) for name, coro in systems_to_run if name == "assets"]

    # Fire sync systems in thread pool
    loop = asyncio.get_event_loop()
    tasks = []

    if sync_systems:
        tasks.extend([
            loop.run_in_executor(executor, coro)
            for _, coro in sync_systems
        ])

    # Fire async systems directly
    if async_systems:
        for name, coro in async_systems:
            tasks.append(coro)

    results_list = await asyncio.gather(*tasks, return_exceptions=False)

    executor.shutdown(wait=False)

    # Map results by order
    result_map: Dict[str, Any] = {}
    all_systems = sync_systems + async_systems
    for (name, _), result in zip(all_systems, results_list):
        result_map[name] = result

    # Update system statuses
    for name in result_map:
        if name in job.systems:
            job.systems[name].status = "done"
            job.systems[name].finished_at = time.time()

    backend = result_map.get("backend")
    ui_plan = result_map.get("ui")
    godot_f = result_map.get("godot")
    balance = result_map.get("balance")
    economy = result_map.get("economy")
    assets = result_map.get("assets")

    # ── Phase 2.5: Conflict Check ─────────────────────────────────────────────
    job.status = JobStatus.STITCHING  # Reuse STITCHING status for conflict check
    _persist_mmo_job(job)

    try:
        # Build artifacts dict for conflict checker
        artifacts = {
            "backend": backend.all_files() if backend else {},
            "godot": godot_f if godot_f else {},
            "ui": {
                "zustand_store_code": ui_plan.zustand_store_code if ui_plan else "",
                "ws_client_code": ui_plan.ws_client_code if ui_plan else "",
                "types_code": ui_plan.types_code if ui_plan else "",
                "router_config": ui_plan.router_config if ui_plan else "",
            } if ui_plan else {},
        }

        conflict_report: ConflictReport = await loop.run_in_executor(
            None, run_conflict_checks, spec, artifacts
        )

        logger.info("job=%s conflict check: %d conflicts (%d errors, %d warnings)",
                    job.job_id, len(conflict_report.conflicts),
                    sum(1 for c in conflict_report.conflicts if c.severity.value == "error"),
                    sum(1 for c in conflict_report.conflicts if c.severity.value == "warning"))

        if conflict_report.has_errors:
            logger.error("job=%s conflict check FAILED with errors", job.job_id)
            for conflict in conflict_report.conflicts:
                if conflict.severity.value == "error":
                    logger.error("  - %s: %s", conflict.type.value, conflict.message)

        # Store conflict report in job for later reference
        job.conflict_report = conflict_report.to_dict()

    except Exception as e:
        logger.warning("job=%s conflict check failed: %s", job.job_id, e)
        job.conflict_report = {"error": str(e)}

    # ── Phase 3: Stitch ZIP ───────────────────────────────────────────────────
    job.status = JobStatus.STITCHING
    _persist_mmo_job(job)
    try:
        loop = asyncio.get_event_loop()
        stitch_result = await loop.run_in_executor(
            None, stitch_project, spec, backend, godot_f, ui_plan, balance, economy, assets
        )
        job.zip_bytes = stitch_result.zip_bytes
        job.manifest = stitch_result.manifest
        safe_title = spec.title.lower().replace(" ", "-")[:40]
        job.zip_filename = f"{safe_title}-prosper-build.zip"
    except Exception as e:
        job.status = JobStatus.FAILED
        job.error = f"Stitch failed: {e}"
        job.finished_at = time.time()
        _persist_mmo_job(job)
        logger.exception("job=%s stitch failed", job.job_id)
        return

    job.status = JobStatus.DONE
    job.finished_at = time.time()
    _persist_mmo_job(job)
    # Unregister job from conflict registry
    if job.spec:
        from core.conductor_registry import unregister_job
        unregister_job(job.spec, job.job_id)
    logger.info("job=%s DONE elapsed=%.1fs zip_kb=%.1f",
                job.job_id, job.elapsed_s(), len(job.zip_bytes) / 1024)


# ── Request / Response schemas ─────────────────────────────────────────────────

class StartJobRequest(BaseModel):
    gdd_text: str = Field(..., min_length=50, description="Full GDD text")
    filename: str = Field("gdd.txt", description="Original filename")
    generate_backend: bool = Field(True, description="Generate FastAPI microservices")
    generate_ui: bool     = Field(True, description="Generate React/Zustand UI plan")
    generate_godot: bool  = Field(True, description="Generate Godot 4 project")
    run_balance: bool     = Field(True, description="Run Monte Carlo balance simulation")
    run_economy: bool     = Field(True, description="Run economy progression simulation")
    balance_simulations: int = Field(200, ge=50, le=2000,
                                     description="Simulations per combat matchup")
    economy_days: int    = Field(90, ge=7, le=365, description="Days to simulate")
    economy_players: int = Field(300, ge=10, le=5000, description="Player agents to simulate")
    gdd_id: Optional[str] = Field(None, description="Optional GDD ID for extra context from uploaded docs")


class JobStatusResponse(BaseModel):
    job_id: str
    status: str
    elapsed_s: float
    genre: Optional[str]
    title: Optional[str]
    systems: dict
    zip_ready: bool
    zip_size_kb: Optional[float]
    manifest_roots: list[str]
    error: Optional[str]


# ── Route handlers ─────────────────────────────────────────────────────────────

@router.post(
    "/start",
    status_code=status.HTTP_202_ACCEPTED,
    summary="Start a parallel MMO build job",
    description=(
        "Submits a GDD and starts generating the full game project in parallel. "
        "All subsystems (backend, UI, Godot, balance, economy) run concurrently. "
        "Poll /status until status=done, then /download to get the ZIP."
    ),
)
async def start_build(body: StartJobRequest, background_tasks: BackgroundTasks) -> dict:
    _prune_jobs()
    job_id = str(uuid.uuid4())

    job = BuildJob(
        job_id=job_id,
        gdd_text=body.gdd_text,
        options={
            "filename": body.filename,
            "generate_backend": body.generate_backend,
            "generate_ui": body.generate_ui,
            "generate_godot": body.generate_godot,
            "run_balance": body.run_balance,
            "run_economy": body.run_economy,
            "balance_simulations": body.balance_simulations,
            "economy_days": body.economy_days,
            "economy_players": body.economy_players,
            "gdd_id": body.gdd_id,
        },
    )
    _JOBS[job_id] = job
    background_tasks.add_task(_run_build, job)

    return {
        "job_id": job_id,
        "status": "pending",
        "message": "Build job accepted. Poll /status for progress.",
        "poll_url": f"/game/mmo-conductor/{job_id}/status",
        "download_url": f"/game/mmo-conductor/{job_id}/download",
    }


@router.get(
    "/{job_id}/status",
    response_model=JobStatusResponse,
    summary="Poll build job status",
)
async def get_status(job_id: str) -> JobStatusResponse:
    job = _JOBS.get(job_id)
    if job is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,
                            detail=f"Job {job_id} not found")
    d = job.to_status_dict()
    return JobStatusResponse(**d)


@router.get(
    "/{job_id}/download",
    summary="Download generated project ZIP",
    description="Returns the ZIP archive once status=done. Streams directly to client.",
)
async def download_zip(job_id: str) -> StreamingResponse:
    job = _JOBS.get(job_id)
    if job is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,
                            detail=f"Job {job_id} not found")
    if job.status == JobStatus.FAILED:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                            detail=f"Build failed: {job.error}")
    if job.status != JobStatus.DONE or job.zip_bytes is None:
        raise HTTPException(status_code=status.HTTP_425_TOO_EARLY,
                            detail=f"Build not ready yet. Status: {job.status}")

    filename = job.zip_filename or "prosper-build.zip"
    return StreamingResponse(
        content=io.BytesIO(job.zip_bytes),
        media_type="application/zip",
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"',
            "Content-Length": str(len(job.zip_bytes)),
            "X-Prosper-Job-Id": job_id,
            "X-Prosper-Game-Title": job.spec.title if job.spec else "unknown",
        },
    )


@router.get(
    "/jobs",
    summary="List all build jobs",
)
async def list_jobs() -> dict:
    jobs = [
        {
            "job_id": j.job_id,
            "status": j.status,
            "title": j.spec.title if j.spec else None,
            "genre": j.spec.genre if j.spec else None,
            "elapsed_s": j.elapsed_s(),
            "zip_ready": j.zip_bytes is not None,
            "zip_size_kb": round(len(j.zip_bytes) / 1024, 1) if j.zip_bytes else None,
        }
        for j in _JOBS.values()
    ]
    jobs.sort(key=lambda j: j["elapsed_s"], reverse=True)
    return {"jobs": jobs, "count": len(jobs)}


@router.delete(
    "/{job_id}",
    summary="Cancel / delete a job",
    status_code=status.HTTP_200_OK,
)
async def delete_job(job_id: str) -> dict:
    job = _JOBS.pop(job_id, None)
    if job is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,
                            detail=f"Job {job_id} not found")
    job.status = JobStatus.CANCELLED
    return {"job_id": job_id, "deleted": True}

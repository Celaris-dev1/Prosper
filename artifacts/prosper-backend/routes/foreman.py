"""
/foreman — Multi-service SaaS factory
=====================================
Coordinates N parallel Builder workers to produce a complete multi-service
project from a single goal.

Endpoints:
    POST   /foreman/start                kick off a multi-service build
    GET    /foreman/jobs                 list every foreman job
    GET    /foreman/jobs/{job_id}        full state including service status
    POST   /foreman/jobs/{job_id}/approve  release a paused (require_approval) job
    DELETE /foreman/jobs/{job_id}        cancel
    GET    /foreman/metrics              counters across the lifetime of this process
    GET    /foreman/workers              list registered workers + status
    POST   /foreman/workers              register a remote worker
    DELETE /foreman/workers/{name}       deregister

Headers honoured by `POST /foreman/start`:
    X-Prosper-Secret           required, matched against PROSPER_SECRET_KEY
    Idempotency-Key            optional; same key returns the same job
    X-Prosper-Worker-Depth     set automatically by remote workers; if
                               present, the foreman REFUSES the request to
                               prevent infinite worker recursion
"""

from __future__ import annotations

from typing import List, Optional

from fastapi import APIRouter, Header, HTTPException, Request
from pydantic import BaseModel, Field

router = APIRouter()


# ── Schemas ────────────────────────────────────────────────────
class ForemanRequest(BaseModel):
    goal: str = Field(..., min_length=20, max_length=8000)
    project_name: str = Field(..., min_length=1, max_length=80)
    run_install: bool = False
    run_smoke: bool = False
    max_iterations: Optional[int] = Field(None, ge=1, le=20)
    require_approval: bool = Field(
        False,
        description="Pause after planning so a human can review the service graph.",
    )
    allow_exec: Optional[bool] = Field(
        None,
        description="Per-request override for PROSPER_BUILDER_ALLOW_EXEC. When unset, env wins.",
    )


class ForemanStartResponse(BaseModel):
    job_id: str
    status: str  # one of foreman.JOB_STATUSES
    started_at: str
    poll_url: str
    approve_url: Optional[str] = None
    cancel_url: str


class ServiceState(BaseModel):
    name: str
    goal: str
    stack: str
    status: str          # pending | running | success | failed | skipped
    exposes_port: Optional[int] = None
    env_vars: List[str] = []
    depends_on: List[str] = []
    summary: str = ""
    worker_name: Optional[str] = None
    worker_job_id: Optional[str] = None
    worker_project_id: Optional[str] = None
    error: str = ""


class ForemanJobResponse(BaseModel):
    id: str
    goal: str
    project_name: str
    status: str
    started_at: str
    ended_at: Optional[str] = None
    plan: dict = {}
    services: List[ServiceState] = []
    merged_project_id: Optional[str] = None
    summary: str = ""
    require_approval: bool = False
    budget: dict = {}
    incoming_depth: int = 0


class ForemanJobSummary(BaseModel):
    id: str
    status: str
    project_name: str
    goal: str
    started_at: str
    ended_at: Optional[str] = None
    service_count: int
    merged_project_id: Optional[str] = None


class ForemanJobsResponse(BaseModel):
    jobs: List[ForemanJobSummary]


class ForemanCancelResponse(BaseModel):
    job_id: str
    cancelled: bool
    status: str


class ForemanApproveResponse(BaseModel):
    job_id: str
    approved: bool


class ForemanMetricsResponse(BaseModel):
    metrics: dict
    active_jobs: int
    total_jobs: int


class WorkerEntry(BaseModel):
    name: str
    kind: str
    status: str  # idle | busy | offline
    current_job: Optional[str] = None
    busy_since: Optional[float] = None
    last_heartbeat: Optional[float] = None
    last_progress: Optional[dict] = None
    url: Optional[str] = None
    version: Optional[str] = None


class WorkersResponse(BaseModel):
    workers: List[WorkerEntry]


class WorkerAddRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=40, pattern=r"^[a-zA-Z0-9_-]+$")
    url: str = Field(..., min_length=8, max_length=500)
    secret: str = Field(..., min_length=8, max_length=200)


class WorkerAddResponse(BaseModel):
    name: str
    url: str
    status: str
    healthy: bool
    version: Optional[str] = None


class WorkerRemoveResponse(BaseModel):
    name: str
    removed: bool


# ── Helpers ────────────────────────────────────────────────────
def _absolute_url(request: Request, path: str) -> str:
    base = str(request.base_url).rstrip("/")
    return f"{base}{path}"


def _reject_recursion(depth_header: Optional[str]) -> None:
    if depth_header and depth_header.strip().isdigit() and int(depth_header) >= 1:
        raise HTTPException(
            status_code=409,
            detail="Refusing to start a foreman job from inside another worker (recursion guard).",
        )


# ── Build orchestration ────────────────────────────────────────
@router.post("/start", summary="Kick off a multi-service build", response_model=ForemanStartResponse)
async def foreman_start(
    req: ForemanRequest,
    request: Request,
    idempotency_key: Optional[str] = Header(None, alias="Idempotency-Key"),
    x_prosper_worker_depth: Optional[str] = Header(None, alias="X-Prosper-Worker-Depth"),
):
    _reject_recursion(x_prosper_worker_depth)
    foreman = request.app.state.foreman
    try:
        job = foreman.start(
            goal=req.goal,
            project_name=req.project_name,
            run_install=req.run_install,
            run_smoke=req.run_smoke,
            max_iterations=req.max_iterations,
            require_approval=req.require_approval,
            allow_exec=req.allow_exec,
            idempotency_key=idempotency_key,
        )
    except RuntimeError as exc:
        raise HTTPException(status_code=429, detail=str(exc))
    return ForemanStartResponse(
        job_id=job.id,
        status=job.status,
        started_at=job.started_at,
        poll_url=_absolute_url(request, f"/foreman/jobs/{job.id}"),
        approve_url=_absolute_url(request, f"/foreman/jobs/{job.id}/approve") if req.require_approval else None,
        cancel_url=_absolute_url(request, f"/foreman/jobs/{job.id}"),
    )


@router.get("/jobs", summary="List every foreman job in this process", response_model=ForemanJobsResponse)
async def foreman_list(request: Request):
    foreman = request.app.state.foreman
    return ForemanJobsResponse(
        jobs=[
            ForemanJobSummary(
                id=j.id,
                status=j.status,
                project_name=j.project_name,
                goal=j.goal[:200],
                started_at=j.started_at,
                ended_at=j.ended_at,
                service_count=len(j.services),
                merged_project_id=j.merged_project_id,
            )
            for j in foreman.list()
        ]
    )


@router.get("/jobs/{job_id}", summary="Full job state including every service", response_model=ForemanJobResponse)
async def foreman_get(job_id: str, request: Request):
    foreman = request.app.state.foreman
    job = foreman.get(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    return ForemanJobResponse(**job.to_dict())


@router.post("/jobs/{job_id}/approve", summary="Release a paused job", response_model=ForemanApproveResponse)
async def foreman_approve(job_id: str, request: Request):
    foreman = request.app.state.foreman
    if not foreman.approve(job_id):
        raise HTTPException(status_code=404, detail="No job awaiting approval with that id.")
    return ForemanApproveResponse(job_id=job_id, approved=True)


@router.delete("/jobs/{job_id}", summary="Cancel a running build", response_model=ForemanCancelResponse)
async def foreman_cancel(job_id: str, request: Request):
    foreman = request.app.state.foreman
    job = foreman.get(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    cancelled = await foreman.cancel(job_id)
    return ForemanCancelResponse(job_id=job_id, cancelled=cancelled, status=job.status)


@router.get("/metrics", summary="Lifetime counters for this orchestrator", response_model=ForemanMetricsResponse)
async def foreman_metrics(request: Request):
    foreman = request.app.state.foreman
    jobs = foreman.list()
    active = sum(
        1
        for j in jobs
        if j.status in ("pending", "planning", "awaiting_approval", "running", "merging")
    )
    return ForemanMetricsResponse(
        metrics=foreman.metrics.snapshot(),
        active_jobs=active,
        total_jobs=len(jobs),
    )


# ── Worker registry ────────────────────────────────────────────
@router.get("/workers", summary="List every registered worker", response_model=WorkersResponse)
async def workers_list(request: Request):
    pool = request.app.state.worker_pool
    return WorkersResponse(workers=[WorkerEntry(**w) for w in pool.list()])


@router.post("/workers", summary="Register a remote Prosper instance as a worker", response_model=WorkerAddResponse)
async def workers_add(req: WorkerAddRequest, request: Request):
    pool = request.app.state.worker_pool
    try:
        worker = await pool.add_remote(req.name, req.url, req.secret)
    except (ValueError, RuntimeError) as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    healthy = await worker.health()
    return WorkerAddResponse(
        name=worker.name,
        url=worker.url,
        status=worker.status,
        healthy=healthy,
        version=getattr(worker, "version", None),
    )


@router.delete("/workers/{name}", summary="Deregister a worker", response_model=WorkerRemoveResponse)
async def workers_remove(name: str, request: Request):
    pool = request.app.state.worker_pool
    if name == "local":
        raise HTTPException(status_code=400, detail="Cannot remove the local worker.")
    removed = await pool.remove(name)
    if not removed:
        raise HTTPException(status_code=404, detail="Worker not found")
    return WorkerRemoveResponse(name=name, removed=True)

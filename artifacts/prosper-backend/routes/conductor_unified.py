"""
Unified Conductor API — single API for both UI conductor pages
================================================================
Replaces: game_conductor.py, game_conductor_mmo.py, game_conductor_v2.py
All UI pages (standalone Conductor page + Game page Conductor tab) use this.
"""
from __future__ import annotations

import asyncio
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, BackgroundTasks, HTTPException, Query
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from conductor.service import get_conductor_service
from conductor.models import ProjectSpec, UnitKind, UnitState
from conductor.models import ProjectPlan, Unit


router = APIRouter(prefix="/api/conductor", tags=["Conductor"])


# ──────────────────────────────────────────────────────────────────────────────
# Request / Response Models
# ──────────────────────────────────────────────────────────────────────────────

class ConductorStartRequest(BaseModel):
    title: str = Field(..., min_length=1, max_length=200)
    description: str = Field(..., min_length=50, description="Full game description with mechanics, systems, progression")
    platform: str = Field(default="godot+gdscript", description="Target platform")
    genre: str = Field(default="rpg", description="Game genre")
    multiplayer: bool = Field(default=False)
    max_players: int = Field(default=4, ge=1, le=100)
    extra_systems: List[str] = Field(default_factory=list, description="Extra system names to include")
    gdd_id: Optional[str] = Field(None, description="Optional GDD ID for context injection")
    auto_approve: bool = Field(default=False, description="Auto-approve all units (dangerous)")
    max_units: Optional[int] = Field(None, description="Max units to build this run")


class ConductorStartResponse(BaseModel):
    job_id: str
    project_id: str
    system_count: int
    systems: List[Dict[str, Any]]
    poll_url: str
    download_url: str
    message: str


class UnitActionRequest(BaseModel):
    project_id: str
    unit_id: str


class UnitDetailResponse(BaseModel):
    id: str
    title: str
    kind: str
    summary: str
    deliverables: List[str]
    depends_on: List[str]
    contracts_in: List[str]
    contracts_out: List[str]
    platform: str
    genre: str
    platform_layer: str
    patch_budget: int
    priority: int
    status: str
    events: List[Dict[str, Any]]


class ProjectStatusResponse(BaseModel):
    project_id: str
    title: str
    platform: str
    genre: str
    units: List[Dict[str, Any]]
    progress: Dict[str, Any]


class ContractListResponse(BaseModel):
    contracts: List[Dict[str, Any]]


class ContractDetailResponse(BaseModel):
    id: str
    kind: str
    owner_unit: str
    version: int
    body: str


# ──────────────────────────────────────────────────────────────────────────────
# Helpers
# ──────────────────────────────────────────────────────────────────────────────

def _req_to_spec(req: ConductorStartRequest) -> "ProjectSpec":
    """Convert web request to conductor ProjectSpec."""
    # Generate a deterministic project ID from title
    import hashlib
    project_id = hashlib.md5(req.title.encode()).hexdigest()[:8]

    return ProjectSpec(
        id=project_id,
        title=req.title,
        one_liner=req.description[:200],
        description=req.description,
        constraints=req.extra_systems,
        target_stack={
            "language": "gdscript" if req.platform.startswith("godot") else "python",
            "engine": req.platform.split("+")[0],
            "backend": "fastapi",
            "database": "sqlite",
            "orchestration": "docker-compose",
        },
    )


# ──────────────────────────────────────────────────────────────────────────────
# Routes
# ──────────────────────────────────────────────────────────────────────────────

@router.post("/start", response_model=ConductorStartResponse, status_code=202)
async def start_conductor_build(req: ConductorStartRequest, background_tasks: BackgroundTasks):
    """
    Start a new conductor build.
    Returns job_id and system list immediately; build runs in background.
    """
    import hashlib

    # Convert request to spec
    spec = _req_to_spec(req)

    # Get service and start build
    service = get_conductor_service()
    job_id = await service.start_build(spec, {
        "auto_approve": req.auto_approve,
        "max_units": req.max_units,
        "multiplayer": req.multiplayer,
        "platform": req.platform,
        "genre": req.genre,
    })

    # Get the plan to return system list
    service_instance = get_conductor_service()
    plan = service_instance.store.get_plan(spec.id)

    systems = []
    if plan:
        for u in plan.units:
            systems.append({
                "id": u.id,
                "title": u.title,
                "kind": u.kind.value,
                "summary": u.summary,
                "depends_on": u.depends_on,
                "platform": u.platform,
                "genre": u.genre,
            })

    return ConductorStartResponse(
        job_id=spec.id,  # Use spec.id as job_id
        project_id=spec.id,
        system_count=len(systems),
        systems=systems,
        poll_url=f"/api/conductor/status/{spec.id}",
        download_url=f"/api/conductor/download/{spec.id}",
        message=f"Conductor build started — {len(systems)} systems queued",
    )


@router.get("/status/{project_id}", response_model=ProjectStatusResponse)
async def get_build_status(project_id: str):
    """Get current build status for a project."""
    service = get_conductor_service()
    status = service.get_status(project_id)

    if "error" in status:
        raise HTTPException(status_code=404, detail=status["error"])

    return ProjectStatusResponse(**status)


@router.get("/unit/{project_id}/{unit_id}", response_model=UnitDetailResponse)
async def get_unit_detail(project_id: str, unit_id: str):
    """Get detailed info for a specific unit."""
    service = get_conductor_service()
    detail = service.get_unit_detail(project_id, unit_id)

    if "error" in detail:
        raise HTTPException(status_code=404, detail=detail["error"])

    return UnitDetailResponse(**detail)


@router.post("/approve")
async def approve_unit(req: UnitActionRequest):
    """Manually approve a unit (move from AWAITING_REVIEW → APPROVED)."""
    service = get_conductor_service()
    ok = service.approve_unit(req.project_id, req.unit_id)
    if not ok:
        raise HTTPException(status_code=400, detail="Failed to approve unit")
    return {"ok": True, "message": f"Unit {req.unit_id} approved"}


@router.post("/reject")
async def reject_unit(req: UnitActionRequest):
    """Manually reject a unit (move from AWAITING_REVIEW → REJECTED)."""
    service = get_conductor_service()
    ok = service.reject_unit(req.project_id, req.unit_id)
    if not ok:
        raise HTTPException(status_code=400, detail="Failed to reject unit")
    return {"ok": True, "message": f"Unit {req.unit_id} rejected"}


@router.post("/replay")
async def replay_unit(req: UnitActionRequest):
    """Mark a unit as pending so it rebuilds."""
    service = get_conductor_service()
    ok = service.replay_unit(req.project_id, req.unit_id)
    if not ok:
        raise HTTPException(status_code=400, detail="Failed to replay unit")
    return {"ok": True, "message": f"Unit {req.unit_id} marked for rebuild"}


@router.get("/contracts/{project_id}", response_model=ContractListResponse)
async def list_contracts(project_id: str):
    """List all contracts for a project."""
    service = get_conductor_service()
    contracts = service.list_contracts(project_id)
    return ContractListResponse(contracts=contracts)


@router.get("/contract/{project_id}/{contract_id}", response_model=ContractDetailResponse)
async def get_contract(project_id: str, contract_id: str):
    """Get full contract body."""
    service = get_conductor_service()
    contract = service.get_contract(project_id, contract_id)
    if not contract:
        raise HTTPException(status_code=404, detail="Contract not found")
    return ContractDetailResponse(**contract)


@router.get("/download/{project_id}")
async def download_build(project_id: str):
    """Download the completed build as ZIP."""
    service = get_conductor_service()
    zip_bytes = service.download_zip(project_id)
    if not zip_bytes:
        raise HTTPException(status_code=404, detail="Build not ready or not found")

    # Get project title for filename
    status = get_conductor_service().get_status(project_id)
    filename = f"{status.get('title', 'build').lower().replace(' ', '-')}.zip"

    return StreamingResponse(
        iter([zip_bytes]),
        media_type="application/zip",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.get("/projects")
async def list_projects():
    """List all conductor projects."""
    from conductor.service import get_conductor_service
    service = get_conductor_service()
    # This would need a store method - for now return empty
    return {"projects": []}


@router.get("/health")
async def health_check():
    return {"status": "healthy", "service": "conductor"}


@router.get("/health/{project_id}")
async def project_health(project_id: str):
    """Quick diagnostic: units by state + seconds-in-state."""
    import time as _time
    from conductor.service import get_conductor_service
    service = get_conductor_service()
    status = service.get_status(project_id)
    if "error" in status:
        raise HTTPException(status_code=404, detail=status["error"])

    now = _time.time()
    buckets: Dict[str, list] = {}
    for u in status["units"]:
        st = u["status"]
        buckets.setdefault(st, []).append(u["id"])

    return {
        "project_id": project_id,
        "title": status["title"],
        "progress": status["progress"],
        "state_counts": {k: len(v) for k, v in buckets.items()},
        "stuck_building": buckets.get("building", []),
        "awaiting_review": buckets.get("awaiting_review", []),
        "failed": buckets.get("failed", []),
    }
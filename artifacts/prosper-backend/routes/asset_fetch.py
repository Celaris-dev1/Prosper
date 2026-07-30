"""
routes/asset_fetch.py
======================
Phase C2: Asset Acquisition Route

New route: POST /assets/fetch

Accepts a GDDBuildSpec-derived query, dispatches to the Node.js agent service
via its existing HTTP interface (same pattern as routes/learn.py's AGENT_URL
dependency) to browse allowlisted sites, identify matching downloadable assets,
respect each site's robots.txt and license terms, and download to a
job-scoped temp directory.

Returns a manifest: {asset_type, filename, source_url, license} per downloaded file
"""
from __future__ import annotations

import asyncio
import json
import os
import tempfile
import uuid
from dataclasses import asdict
from pathlib import Path
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, BackgroundTasks, HTTPException, Request
from fastapi.responses import JSONResponse, StreamingResponse
from pydantic import BaseModel, Field

from core.asset_router import (
    AssetFetchResult,
    AssetLicense,
    AssetResult,
    AssetType,
    get_asset_router,
)
from core.gdd_parser import GDDBuildSpec

router = APIRouter(prefix="/assets", tags=["assets", "Game Assets"])


# ── Request Models ────────────────────────────────────────────────────────────

class AssetFetchRequest(BaseModel):
    """Request to fetch assets for a game."""
    game_title: str = Field(..., description="Title of the game")
    genre: str = Field(..., description="Game genre (e.g., mmo, rpg, fps)")
    platform: Optional[str] = Field(
        None, description="Target platform (e.g., godot, roblox, phaser, pygame, unity)"
    )
    asset_types: Optional[List[str]] = Field(
        None,
        description="Specific asset types to fetch (sprite, model, sfx, music, ui, font)",
    )
    max_per_type: int = Field(
        5, ge=1, le=20, description="Maximum assets to fetch per type"
    )


class AssetFetchBySpecRequest(BaseModel):
    """Request to fetch assets using a full GDDBuildSpec."""
    spec: Dict[str, Any] = Field(..., description="GDDBuildSpec as dictionary")
    asset_types: Optional[List[str]] = Field(
        None,
        description="Specific asset types to fetch",
    )
    max_per_type: int = Field(
        5, ge=1, le=20, description="Maximum assets to fetch per type"
    )


# ── In-Memory Job Store ──────────────────────────────────────────────────────

_ASSET_JOBS: Dict[str, Dict[str, Any]] = {}
_ASSET_JOB_MAX = 20  # Maximum concurrent asset jobs


def _prune_jobs():
    """Remove old completed jobs."""
    if len(_ASSET_JOBS) >= _ASSET_JOB_MAX:
        completed = [k for k, v in _ASSET_JOBS.items() if v.get("status") == "done"]
        for old in completed[:5]:
            del _ASSET_JOBS[old]


# ── Route Handlers ───────────────────────────────────────────────────────────

@router.post(
    "/fetch",
    summary="Fetch game assets based on genre/platform",
    description=(
        "Accepts a GDDBuildSpec-derived query, dispatches to the Node.js agent "
        "service to browse allowlisted sites (OpenGameArt, Kenney.nl, Freesound, "
        "Incompetech) and download matching assets. Returns a manifest with "
        "asset metadata including source and license information."
    ),
    response_description="Asset fetch job result with manifest",
)
async def fetch_assets(
    body: AssetFetchRequest,
    background_tasks: BackgroundTasks,
    request: Request,
) -> JSONResponse:
    """
    Phase C2: Fetch game assets.

    Dispatches to Node.js agent to browse free game-asset sites and download
    matching sprite/model, sound effect, and music assets.
    """
    _prune_jobs()

    job_id = str(uuid.uuid4())
    temp_dir = tempfile.mkdtemp(prefix=f"prosper_assets_{job_id}_")

    job = {
        "id": job_id,
        "status": "pending",
        "game_title": body.game_title,
        "genre": body.genre,
        "platform": body.platform,
        "asset_types": body.asset_types,
        "max_per_type": body.max_per_type,
        "temp_dir": temp_dir,
        "result": None,
        "error": None,
        "created_at": asyncio.get_event_loop().time(),
    }
    _ASSET_JOBS[job_id] = job

    background_tasks.add_task(
        _run_asset_fetch,
        job_id=job_id,
        game_title=body.game_title,
        genre=body.genre,
        platform=body.platform,
        asset_types=body.asset_types,
        max_per_type=body.max_per_type,
        temp_dir=temp_dir,
    )

    return JSONResponse(
        content={
            "job_id": job_id,
            "status": "pending",
            "message": "Asset fetch job accepted. Poll /assets/fetch/{job_id}/status for progress.",
            "poll_url": f"/assets/fetch/{job_id}/status",
            "download_url": f"/assets/fetch/{job_id}/download",
        }
    )


@router.post(
    "/fetch/by-spec",
    summary="Fetch game assets using GDDBuildSpec",
    description=(
        "Fetch assets using a complete GDDBuildSpec. Useful when you have the "
        "full spec from the GDD parser."
    ),
)
async def fetch_assets_by_spec(
    body: AssetFetchBySpecRequest,
    background_tasks: BackgroundTasks,
    request: Request,
) -> JSONResponse:
    """Fetch assets using a full GDDBuildSpec."""
    _prune_jobs()

    job_id = str(uuid.uuid4())
    temp_dir = tempfile.mkdtemp(prefix=f"prosper_assets_{job_id}_")

    # Convert spec dict to GDDBuildSpec
    spec = GDDBuildSpec(**body.spec)

    job = {
        "id": job_id,
        "status": "pending",
        "spec": body.spec,
        "asset_types": body.asset_types,
        "max_per_type": body.max_per_type,
        "temp_dir": temp_dir,
        "result": None,
        "error": None,
        "created_at": asyncio.get_event_loop().time(),
    }
    _ASSET_JOBS[job_id] = job

    background_tasks.add_task(
        _run_asset_fetch_by_spec,
        job_id=job_id,
        spec=spec,
        asset_types=body.asset_types,
        max_per_type=body.max_per_type,
        temp_dir=temp_dir,
    )

    return JSONResponse(
        content={
            "job_id": job_id,
            "status": "pending",
            "message": "Asset fetch job accepted.",
            "poll_url": f"/assets/fetch/{job_id}/status",
            "download_url": f"/assets/fetch/{job_id}/download",
        }
    )


@router.get(
    "/fetch/{job_id}/status",
    summary="Poll asset fetch job status",
    response_description="Current status of the asset fetch job",
)
async def get_asset_fetch_status(job_id: str) -> JSONResponse:
    """Get the status of an asset fetch job."""
    job = _ASSET_JOBS.get(job_id)

    if job is None:
        raise HTTPException(status_code=404, detail=f"Job {job_id} not found")

    if job.get("status") == "done" and job.get("result"):
        result = job["result"]
        return JSONResponse(
            content={
                "status": "done",
                "job_id": job_id,
                "game_title": job.get("game_title", "Unknown"),
                "total_assets": len(result.get("assets", [])),
                "total_errors": len(result.get("errors", [])),
                "assets": result.get("assets", []),
                "errors": result.get("errors", []),
                "completed_at": job.get("completed_at"),
            }
        )
    elif job.get("status") == "failed":
        return JSONResponse(
            content={
                "status": "failed",
                "job_id": job_id,
                "error": job.get("error", "Unknown error"),
            }
        )
    else:
        return JSONResponse(
            content={
                "status": job.get("status", "pending"),
                "job_id": job_id,
                "message": "Job is still running",
            }
        )


@router.get(
    "/fetch/{job_id}/download",
    summary="Download fetched assets as ZIP",
    response_class=StreamingResponse,
)
async def download_assets(job_id: str) -> StreamingResponse:
    """Download all fetched assets as a ZIP archive."""
    job = _ASSET_JOBS.get(job_id)

    if job is None:
        raise HTTPException(status_code=404, detail=f"Job {job_id} not found")

    if job.get("status") != "done":
        raise HTTPException(
            status_code=400,
            detail=f"Job {job_id} is not complete. Status: {job.get('status')}",
        )

    temp_dir = job.get("temp_dir")
    if not temp_dir or not os.path.exists(temp_dir):
        raise HTTPException(
            status_code=404, detail="Asset files not found. They may have been cleaned up."
        )

    # Create ZIP on the fly
    import zipfile
    import io

    zip_buffer = io.BytesIO()
    with zipfile.ZipFile(zip_buffer, 'w', zipfile.ZIP_DEFLATED) as zf:
        # Add all files from temp directory
        for root, dirs, files in os.walk(temp_dir):
            for file in files:
                filepath = os.path.join(root, file)
                arcname = os.path.relpath(filepath, temp_dir)
                zf.write(filepath, arcname)

        # Add LICENSES.md
        result = job.get("result")
        if result and result.get("assets"):
            assets = [AssetResult(**a) for a in result["assets"]]
            router = get_asset_router()
            licenses_content = router.generate_licenses_file(
                assets, os.path.join(temp_dir, "LICENSES.md")
            )
            zf.write(licenses_content, "LICENSES.md")

    zip_buffer.seek(0)

    return StreamingResponse(
        content=zip_buffer,
        media_type="application/zip",
        headers={
            "Content-Disposition": f'attachment; filename="{job_id}_assets.zip"',
            "Content-Length": str(len(zip_buffer.getvalue())),
        },
    )


@router.get(
    "/fetch/{job_id}/manifest",
    summary="Get asset manifest only",
    response_description="Manifest of fetched assets with metadata",
)
async def get_asset_manifest(job_id: str) -> JSONResponse:
    """Get the manifest of fetched assets without downloading files."""
    job = _ASSET_JOBS.get(job_id)

    if job is None:
        raise HTTPException(status_code=404, detail=f"Job {job_id} not found")

    if job.get("status") != "done":
        raise HTTPException(
            status_code=400,
            detail=f"Job {job_id} is not complete. Status: {job.get('status')}",
        )

    result = job.get("result", {})
    return JSONResponse(content=result)


@router.get(
    "/fetch/jobs",
    summary="List all asset fetch jobs",
    response_description="List of all asset fetch jobs",
)
async def list_asset_jobs() -> JSONResponse:
    """List all asset fetch jobs."""
    jobs = []
    for job_id, job in _ASSET_JOBS.items():
        jobs.append({
            "job_id": job_id,
            "status": job.get("status", "unknown"),
            "game_title": job.get("game_title", "Unknown"),
            "genre": job.get("genre", ""),
            "platform": job.get("platform", ""),
            "created_at": job.get("created_at"),
            "completed_at": job.get("completed_at"),
            "total_assets": len(job.get("result", {}).get("assets", [])) if job.get("result") else 0,
        })

    return JSONResponse(content={"jobs": jobs, "count": len(jobs)})


@router.delete(
    "/fetch/{job_id}",
    summary="Cancel/delete an asset fetch job",
    status_code=200,
)
async def delete_asset_job(job_id: str) -> JSONResponse:
    """Cancel or delete an asset fetch job."""
    job = _ASSET_JOBS.pop(job_id, None)

    if job is None:
        raise HTTPException(status_code=404, detail=f"Job {job_id} not found")

    # Clean up temp directory
    temp_dir = job.get("temp_dir")
    if temp_dir and os.path.exists(temp_dir):
        import shutil
        try:
            shutil.rmtree(temp_dir)
        except Exception:
            pass

    return JSONResponse(
        content={"job_id": job_id, "deleted": True, "status": "deleted"}
    )


# ── Background Task Implementations ───────────────────────────────────────────

async def _run_asset_fetch(
    job_id: str,
    game_title: str,
    genre: str,
    platform: Optional[str],
    asset_types: Optional[List[str]],
    max_per_type: int,
    temp_dir: str,
):
    """Run asset fetch in background."""
    job = _ASSET_JOBS.get(job_id)
    if not job:
        return

    try:
        job["status"] = "running"

        # Create a minimal spec
        spec = GDDBuildSpec(
            title=game_title,
            genre=genre,
            platform=platform or "",
        )

        # Convert asset type strings to enums
        type_enums = None
        if asset_types:
            type_enums = [AssetType(at) for at in asset_types]

        # Fetch assets
        router = get_asset_router()
        router.max_assets_per_type = max_per_type
        result = await router.fetch_assets(spec, job_id, type_enums)

        # Convert to serializable dict
        job["result"] = {
            "job_id": result.job_id,
            "game_title": result.game_title,
            "assets": [a.to_dict() for a in result.assets],
            "errors": result.errors,
            "total_fetched": result.total_fetched,
            "total_failed": result.total_failed,
            "cache_hits": result.cache_hits,
        }
        job["status"] = "done"
        job["completed_at"] = asyncio.get_event_loop().time()

    except Exception as e:
        job["status"] = "failed"
        job["error"] = str(e)
        job["completed_at"] = asyncio.get_event_loop().time()


async def _run_asset_fetch_by_spec(
    job_id: str,
    spec: GDDBuildSpec,
    asset_types: Optional[List[str]],
    max_per_type: int,
    temp_dir: str,
):
    """Run asset fetch by spec in background."""
    job = _ASSET_JOBS.get(job_id)
    if not job:
        return

    try:
        job["status"] = "running"

        # Convert asset type strings to enums
        type_enums = None
        if asset_types:
            type_enums = [AssetType(at) for at in asset_types]

        # Fetch assets
        router = get_asset_router()
        router.max_assets_per_type = max_per_type
        result = await router.fetch_assets(spec, job_id, type_enums)

        # Convert to serializable dict
        job["result"] = {
            "job_id": result.job_id,
            "game_title": result.game_title,
            "assets": [a.to_dict() for a in result.assets],
            "errors": result.errors,
            "total_fetched": result.total_fetched,
            "total_failed": result.total_failed,
            "cache_hits": result.cache_hits,
        }
        job["status"] = "done"
        job["completed_at"] = asyncio.get_event_loop().time()

    except Exception as e:
        job["status"] = "failed"
        job["error"] = str(e)
        job["completed_at"] = asyncio.get_event_loop().time()

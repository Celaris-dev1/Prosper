"""
Game Assets Route — Prosper 3.2
=================================
Asset generation endpoints for game sprites, 3D models, audio, and thumbnails.

POST /game/assets/generate       — start asset generation from a game spec
GET  /game/assets/{job_id}       — poll asset job status
GET  /game/assets                — list all asset jobs
POST /game/assets/{job_id}/upload-roblox — push assets to Roblox as Decals/Audio
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional
from fastapi import APIRouter, BackgroundTasks, HTTPException
from pydantic import BaseModel

from core.game_asset_pipeline import (
    GameAssetPipeline, get_asset_job, list_asset_jobs
)
from core.roblox_client import RobloxClient

router = APIRouter(tags=["game-assets"])


class AssetGenerateRequest(BaseModel):
    game_spec: Dict[str, Any]


class AssetFetchRequest(BaseModel):
    spec: Dict[str, Any]
    asset_types: List[str] = ["sprite", "sfx", "music"]


class RobloxUploadRequest(BaseModel):
    universe_id: Optional[str] = None
    creator_id: Optional[str] = None


@router.post("/fetch")
async def fetch_assets(req: AssetFetchRequest):
    """Fetch assets from free asset sites using the asset router."""
    from core.asset_router import fetch_assets_for_spec
    from core.gdd_parser import GDDBuildSpec

    spec = GDDBuildSpec(**req.spec)
    result = await fetch_assets_for_spec(spec)
    return result.to_dict()


@router.post("/generate")
async def generate_assets(req: AssetGenerateRequest, background: BackgroundTasks):
    """Start asset generation for a game spec."""
    pipeline = GameAssetPipeline(req.game_spec)
    background.add_task(pipeline.run)
    return {
        "job_id": pipeline.job.id,
        "game_title": pipeline.job.game_title,
        "message": f"Asset generation started. Poll GET /game/assets/{pipeline.job.id}",
    }


@router.get("/{job_id}")
async def get_asset_job_status(job_id: str):
    """Poll an asset generation job for status and results."""
    job = get_asset_job(job_id)
    if not job:
        raise HTTPException(404, f"Asset job '{job_id}' not found")
    return job.to_dict()


@router.get("")
async def list_jobs():
    """List all asset generation jobs."""
    return list_asset_jobs()


@router.post("/{job_id}/upload-roblox")
async def upload_assets_to_roblox(job_id: str, req: RobloxUploadRequest):
    """Upload generated sprite/audio assets to Roblox as Decals and Sound assets."""
    from core.roblox_client import RobloxClient, is_configured
    if not is_configured():
        raise HTTPException(503, "ROBLOX_API_KEY not set")

    job = get_asset_job(job_id)
    if not job:
        raise HTTPException(404, "Asset job not found")
    if job.status not in ("done", "done_with_errors"):
        raise HTTPException(400, f"Asset job not complete (status: {job.status})")

    results = []
    async with RobloxClient() as client:
        for asset in job.assets:
            if asset.local_path and asset.asset_type in ("sprite", "icon"):
                import pathlib
                p = pathlib.Path(asset.local_path)
                if p.exists() and p.suffix in (".png", ".jpg", ".jpeg"):
                    try:
                        op = await client.upload_image(
                            file_path=str(p),
                            name=asset.name,
                            creator_id=req.creator_id,
                        )
                        op_id = op.get("operationId", "")
                        if op_id:
                            final = await client.poll_asset_operation(op_id)
                            asset.roblox_asset_id = str(
                                final.get("response", {}).get("assetId", "")
                            )
                        results.append({"name": asset.name, "roblox_asset_id": asset.roblox_asset_id, "ok": True})
                    except Exception as e:
                        results.append({"name": asset.name, "error": str(e), "ok": False})

    return {"uploaded": len([r for r in results if r.get("ok")]), "results": results}


RobloxClient.__aenter__ = lambda self: self
RobloxClient.__aexit__ = lambda self, *a: self.close()

"""
Roblox Route — Prosper 3.2
==============================
Roblox Open Cloud operations: upload places, manage assets,
publish experiences, and run the full game pipeline end-to-end.

POST /roblox/build           — Natural language → build → upload → publish
POST /roblox/upload          — Upload pre-built game zip to Roblox
POST /roblox/publish/{uid}   — Publish a universe
GET  /roblox/experiences     — List user's experiences
GET  /roblox/places/{uid}    — List places in a universe
GET  /roblox/datastores/{uid} — List DataStores in a universe
POST /roblox/message/{uid}   — Publish cross-server MessagingService message
GET  /roblox/status          — Check if Roblox API key is configured
"""
from __future__ import annotations

import asyncio
import os
import tempfile
import zipfile
from pathlib import Path
from typing import Any, Dict, Optional

from fastapi import APIRouter, BackgroundTasks, HTTPException, UploadFile, File
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from core.roblox_client import RobloxClient, is_configured

router = APIRouter(tags=["roblox"])


# ── Request models ─────────────────────────────────────────────────────────

class RobloxBuildRequest(BaseModel):
    description: str
    universe_id: Optional[str] = None
    place_id: Optional[str] = None
    auto_publish: bool = False
    generate_assets: bool = False

class RobloxPublishRequest(BaseModel):
    place_id: Optional[str] = None
    rbxl_path: Optional[str] = None
    version_type: str = "Published"

class RobloxMessageRequest(BaseModel):
    topic: str
    message: str

class RobloxDataStoreRequest(BaseModel):
    datastore_name: str
    entry_key: str
    value: Any = None


# ── GET /roblox/status ─────────────────────────────────────────────────────

@router.get("/status")
async def roblox_status():
    """Check Roblox API configuration status."""
    configured = is_configured()
    universe_id = os.getenv("ROBLOX_UNIVERSE_ID", "")
    creator_id  = os.getenv("ROBLOX_CREATOR_ID", "")
    return {
        "configured": configured,
        "api_key_set": configured,
        "universe_id_set": bool(universe_id),
        "creator_id_set": bool(creator_id),
        "setup_url": "https://create.roblox.com/settings/credentials",
        "docs_url": "https://create.roblox.com/docs/cloud/open-cloud",
    }


# ── POST /roblox/build ─────────────────────────────────────────────────────

@router.post("/build")
async def roblox_build(req: RobloxBuildRequest, background: BackgroundTasks):
    """
    Full pipeline: natural language → game code → upload to Roblox.

    Requires ROBLOX_API_KEY to upload. If not set, still builds locally
    and returns a download link.
    """
    from routes.game import start_game_build, GameBuildRequest
    from fastapi import Request as FRequest

    # Force roblox+lua platform
    description = req.description
    if "roblox" not in description.lower():
        description = description + " (Roblox game)"

    build_req = GameBuildRequest(
        description=description,
        platform="roblox+lua",
        generate_assets=req.generate_assets,
    )

    # Kick off the game build
    from core.game_architect import parse_game_description, generate_game_scaffold_prompt
    from core.game_stitcher import GameStitcher, extract_files_from_builder_output
    from core.llm import llm_call
    import uuid, time

    spec = await parse_game_description(description)
    spec["platform"] = "roblox+lua"

    job_id = str(uuid.uuid4())
    job = {
        "id": job_id,
        "description": description,
        "spec": spec,
        "status": "pending",
        "events": [],
        "files": {},
        "download_url": None,
        "roblox_upload": None,
        "started_at": time.time(),
        "ended_at": None,
    }

    from routes.game import _game_jobs, GAME_OUTPUT_DIR, _run_game_build
    _game_jobs[job_id] = job

    background.add_task(
        _run_roblox_pipeline,
        job,
        req.universe_id,
        req.place_id,
        req.auto_publish,
        req.generate_assets,
    )

    return {
        "job_id": job_id,
        "spec": spec,
        "message": (
            f"Building Roblox game '{spec.get('title', '?')}'. "
            f"Poll GET /game/build/{job_id} for progress. "
            + (f"Will upload to universe {req.universe_id}." if req.universe_id else
               "Set ROBLOX_UNIVERSE_ID to auto-upload.")
        ),
    }


# ── POST /roblox/upload ────────────────────────────────────────────────────

@router.post("/upload")
async def upload_game_zip(
    file: UploadFile = File(...),
    universe_id: Optional[str] = None,
    place_id: Optional[str] = None,
    version_type: str = "Published",
):
    """
    Upload a pre-built game .rbxl or .zip (containing .rbxl) to Roblox.
    Requires ROBLOX_API_KEY.
    """
    _require_roblox()

    contents = await file.read()
    suffix = Path(file.filename or "game.rbxl").suffix.lower()

    with tempfile.TemporaryDirectory() as tmpdir:
        if suffix == ".zip":
            # Extract zip and find the .rbxl file
            zip_path = Path(tmpdir) / "game.zip"
            zip_path.write_bytes(contents)
            with zipfile.ZipFile(zip_path) as zf:
                zf.extractall(tmpdir)
            rbxl_files = list(Path(tmpdir).rglob("*.rbxl"))
            if not rbxl_files:
                rbxl_files = list(Path(tmpdir).rglob("*.rbxlx"))
            if not rbxl_files:
                raise HTTPException(400, "No .rbxl file found in the uploaded zip")
            rbxl_path = str(rbxl_files[0])
        else:
            rbxl_path = Path(tmpdir) / file.filename
            rbxl_path.write_bytes(contents)
            rbxl_path = str(rbxl_path)

        async with RobloxClient() as client:
            result = await client.publish_place(
                rbxl_path=rbxl_path,
                universe_id=universe_id,
                place_id=place_id,
                version_type=version_type,
            )

    return {
        "success": True,
        "version_number": result.get("versionNumber"),
        "place_id": result.get("placeId"),
        "version_type": version_type,
    }


# ── GET /roblox/experiences ────────────────────────────────────────────────

@router.get("/experiences/{universe_id}")
async def get_experience(universe_id: str):
    """Fetch metadata for a Roblox experience."""
    _require_roblox()
    async with RobloxClient() as client:
        return await client.get_experience(universe_id)


@router.get("/places/{universe_id}")
async def list_places(universe_id: str):
    """List all places in a Roblox experience."""
    _require_roblox()
    async with RobloxClient() as client:
        return {"places": await client.list_places(universe_id)}


# ── GET /roblox/datastores/{universe_id} ─────────────────────────────────

@router.get("/datastores/{universe_id}")
async def list_datastores(universe_id: str):
    """List all DataStores in a Roblox experience."""
    _require_roblox()
    async with RobloxClient() as client:
        return {"datastores": await client.list_datastores(universe_id)}


@router.get("/datastores/{universe_id}/{datastore_name}/{entry_key}")
async def get_datastore_entry(universe_id: str, datastore_name: str, entry_key: str):
    """Read a DataStore entry from a live Roblox experience."""
    _require_roblox()
    async with RobloxClient() as client:
        return await client.get_datastore_entry(datastore_name, entry_key, universe_id)


# ── POST /roblox/message/{universe_id} ───────────────────────────────────

@router.post("/message/{universe_id}")
async def publish_message(universe_id: str, req: RobloxMessageRequest):
    """Send a cross-server MessagingService message to all live servers."""
    _require_roblox()
    async with RobloxClient() as client:
        return await client.publish_message(req.topic, req.message, universe_id)


# ── Helpers ────────────────────────────────────────────────────────────────

def _require_roblox():
    if not is_configured():
        raise HTTPException(
            503,
            detail={
                "error": "ROBLOX_API_KEY is not configured.",
                "setup": "Get a key at https://create.roblox.com/settings/credentials",
                "env_var": "ROBLOX_API_KEY",
            },
        )


async def _run_roblox_pipeline(
    job: Dict,
    universe_id: Optional[str],
    place_id: Optional[str],
    auto_publish: bool,
    gen_assets: bool,
):
    """Full pipeline: build game → stitch → zip → optionally upload to Roblox."""
    from routes.game import _run_game_build
    await _run_game_build(job, deliver_telegram=False, gen_assets=gen_assets, run_tests=False, max_patch_rounds=3)

    if job["status"] != "done":
        return

    if not auto_publish or not is_configured():
        return

    zip_path = job.get("zip_path")
    if not zip_path:
        return

    def emit(t, m):
        import time
        job["events"].append({"time": time.time(), "type": t, "message": m})

    try:
        emit("info", "☁️ Uploading to Roblox...")
        async with RobloxClient() as client:
            # Extract rbxl from zip and upload
            import tempfile, zipfile as zf
            with tempfile.TemporaryDirectory() as tmpdir:
                with zf.ZipFile(zip_path) as z:
                    z.extractall(tmpdir)
                rbxl_files = list(Path(tmpdir).rglob("*.rbxl"))
                if rbxl_files:
                    result = await client.publish_place(
                        rbxl_path=str(rbxl_files[0]),
                        universe_id=universe_id,
                        place_id=place_id,
                        version_type="Published" if auto_publish else "Saved",
                    )
                    job["roblox_upload"] = result
                    emit("success", f"✅ Uploaded to Roblox (v{result.get('versionNumber', '?')})")
                else:
                    emit("info", "No .rbxl file found in output — Rojo project ready for Studio import")
    except Exception as e:
        emit("error", f"Roblox upload failed: {e}")


# ── Async context manager support for RobloxClient ──────────────────────────
RobloxClient.__aenter__ = lambda self: self
RobloxClient.__aexit__ = lambda self, *a: self.close()


# ═══════════════════════════════════════════════════════════════════════════════
# Prosper v5.4 — New Roblox Endpoints
# ═══════════════════════════════════════════════════════════════════════════════

from core.roblox_monetization_manager import (
    monetization_spec_from_gdd, generate_monetization_files
)
from core.economy_simulator import (
    RobloxEconomyConfig, simulate_roblox_revenue
)
from core.roblox_datastore_architect import (
    DataStoreSpec, default_datastore_spec, generate_datastore_files
)
from core.roblox_subscription_system import (
    SubscriptionSpec, default_subscription_spec, generate_subscription_files
)
from core.roblox_regional_pricing import (
    generate_pricing_table, suggest_optimal_base_price,
    generate_pricing_lua_module, format_pricing_report
)
from core.roblox_test_runner import run_tests, RobloxTestResult
from core.roblox_creator_rewards_optimizer import (
    analyze_game_for_creator_rewards
)
from core.roblox_ugc_generator import (
    generate_ugc_concepts, generate_ugc_submission_package
)
from core.live_ops_planner import generate_live_ops_plan


# ── POST /roblox/monetization/preview ────────────────────────────────────────

class MonetizationPreviewRequest(BaseModel):
    game_spec: Dict[str, Any]

@router.post("/monetization/preview")
async def roblox_monetization_preview(req: MonetizationPreviewRequest):
    """Generate six-channel Roblox monetization scaffold files."""
    spec = monetization_spec_from_gdd(req.game_spec)
    files = generate_monetization_files(spec)
    return {
        "channels":      [c.value for c in spec.channels],
        "gamepasses":    [{"id": g.pass_id, "name": g.name, "price": g.price_robux} for g in spec.gamepasses],
        "products":      [{"id": p.product_id, "name": p.name, "price": p.price_robux} for p in spec.products],
        "subscriptions": [{"id": t.tier_id, "name": t.name, "price": t.monthly_robux_price} for t in spec.subscription_tiers],
        "files":         files,
    }


# ── POST /roblox/economy/simulate ────────────────────────────────────────────

class RobloxEconomySimRequest(BaseModel):
    ccu: int = 100
    simulation_days: int = 30
    gamepass_price_robux: int = 100
    gamepass_attach_rate: float = 0.05
    product_prices_robux: list = [25, 100, 500]
    product_purchase_rate: float = 0.03
    subscription_price_robux: int = 199
    subscription_rate: float = 0.01
    rewarded_ad_rpm: float = 3.50
    avg_session_minutes: float = 12.0
    paying_player_ratio: float = 0.05

@router.post("/economy/simulate")
async def roblox_economy_simulate(req: RobloxEconomySimRequest):
    """Monte Carlo Roblox-aware revenue projection by channel."""
    config = RobloxEconomyConfig(
        gamepass_price_robux=req.gamepass_price_robux,
        gamepass_attach_rate=req.gamepass_attach_rate,
        product_prices_robux=req.product_prices_robux or [25, 100, 500],
        product_purchase_rate=req.product_purchase_rate,
        subscription_price_robux=req.subscription_price_robux,
        subscription_rate=req.subscription_rate,
        rewarded_ad_rpm=req.rewarded_ad_rpm,
        avg_session_minutes=req.avg_session_minutes,
        paying_player_ratio=req.paying_player_ratio,
    )
    result = simulate_roblox_revenue(req.ccu, config, req.simulation_days)
    return result.to_dict()


# ── POST /roblox/datastore/generate ──────────────────────────────────────────

class DataStoreGenRequest(BaseModel):
    game_spec: Dict[str, Any]
    enable_backup_store: bool = True
    auto_save_interval: int = 60
    session_lock: bool = True

@router.post("/datastore/generate")
async def roblox_datastore_generate(req: DataStoreGenRequest):
    """Generate production-grade DataManager + DataSchema Luau files."""
    spec = default_datastore_spec(req.game_spec)
    spec.enable_backup_store = req.enable_backup_store
    spec.auto_save_interval  = req.auto_save_interval
    spec.session_lock        = req.session_lock
    files = generate_datastore_files(spec)
    return {
        "datastore_name": spec.datastore_name,
        "schema_version": spec.schema.version,
        "fields": [f.name for f in spec.schema.fields],
        "features": {
            "backup_store": spec.enable_backup_store,
            "session_lock": spec.session_lock,
            "auto_save_interval": spec.auto_save_interval,
        },
        "files": files,
    }


# ── POST /roblox/subscription/generate ───────────────────────────────────────

class SubscriptionGenRequest(BaseModel):
    game_spec: Dict[str, Any]

@router.post("/subscription/generate")
async def roblox_subscription_generate(req: SubscriptionGenRequest):
    """Generate subscription tier system files (server + client + gate)."""
    spec = default_subscription_spec()
    files = generate_subscription_files(spec)
    return {
        "tiers": [
            {"id": t.tier_id, "name": t.name, "price": t.monthly_robux_price, "perks": t.perks}
            for t in spec.tiers
        ],
        "gated_areas": spec.subscriber_only_areas,
        "files": files,
    }


# ── POST /roblox/pricing/regional ────────────────────────────────────────────

class RegionalPricingRequest(BaseModel):
    base_robux_price: int = 100
    game_spec: Optional[Dict[str, Any]] = None
    target_monthly_usd: Optional[float] = None
    expected_ccu: Optional[int] = None

@router.post("/pricing/regional")
async def roblox_regional_pricing(req: RegionalPricingRequest):
    """Generate PPP-adjusted regional pricing table for a Roblox game."""
    if req.target_monthly_usd and req.expected_ccu:
        suggestion = suggest_optimal_base_price(req.target_monthly_usd, req.expected_ccu)
        base = suggestion["recommended_base_price_robux"]
        return {**suggestion, "lua_module": generate_pricing_lua_module(suggestion["pricing_table"])}
    pricing_table = generate_pricing_table(req.base_robux_price)
    return {
        "base_price_robux": req.base_robux_price,
        "pricing_table":    pricing_table,
        "lua_module":       generate_pricing_lua_module(pricing_table),
        "report_markdown":  format_pricing_report(req.base_robux_price),
    }


# ── POST /roblox/test/run ─────────────────────────────────────────────────────

class RobloxTestRequest(BaseModel):
    rbxlx_path: str = ""
    universe_id: Optional[str] = None
    place_id: Optional[str] = None

@router.post("/test/run")
async def roblox_test_run(req: RobloxTestRequest):
    """Run TestEZ tests via remodel CLI or Open Cloud, with static fallback."""
    result = await run_tests(req.rbxlx_path, req.universe_id, req.place_id)
    return result.to_dict()


# ── POST /roblox/creator-rewards/analyze ─────────────────────────────────────

class CreatorRewardsRequest(BaseModel):
    game_spec: Dict[str, Any]
    current_session_minutes: float = 8.0
    ccu: int = 100
    paying_ratio: float = 0.05

@router.post("/creator-rewards/analyze")
async def roblox_creator_rewards_analyze(req: CreatorRewardsRequest):
    """Analyze session loop and recommend Creator Rewards optimizations."""
    report = await analyze_game_for_creator_rewards(
        req.game_spec, req.current_session_minutes, req.ccu, req.paying_ratio)
    return report.to_dict()


# ── POST /roblox/ugc/generate ────────────────────────────────────────────────

class UGCGenerateRequest(BaseModel):
    game_spec: Dict[str, Any]
    num_items: int = 5

@router.post("/ugc/generate")
async def roblox_ugc_generate(req: UGCGenerateRequest):
    """Generate UGC avatar item concepts and submission package."""
    concepts = await generate_ugc_concepts(req.game_spec, req.num_items)
    package  = generate_ugc_submission_package(concepts)
    return {
        "concepts": [c.to_dict() for c in concepts],
        "files":    package,
    }


# ── POST /roblox/live-ops/plan ────────────────────────────────────────────────

class LiveOpsPlanRequest(BaseModel):
    game_spec: Dict[str, Any]
    weeks: int = 12

@router.post("/live-ops/plan")
async def roblox_live_ops_plan(req: LiveOpsPlanRequest):
    """Generate 12-week live ops content calendar + event framework files."""
    plan = await generate_live_ops_plan(req.game_spec, req.weeks)
    return {
        "game_title":      plan.game_title,
        "platform":        plan.platform,
        "weeks":           plan.weeks,
        "events":          [
            {"week": e.week, "name": e.name, "type": e.event_type,
             "duration_days": e.duration_days, "reward": e.reward_description}
            for e in plan.events
        ],
        "calendar_markdown": plan.calendar_markdown,
        "framework_files":   plan.event_framework_files,
    }

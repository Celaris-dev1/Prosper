"""
Game Conductor v2 Route — CC0 Merge
====================================
POST /game/conductor/v2/start      — start a merged conductor job
GET  /game/conductor/v2/{job_id}   — poll with full verifier + patch status
GET  /game/conductor/v2/jobs       — list jobs
GET  /game/conductor/v2/{job_id}/download — download ZIP

Wires together:
1. GameDecomposer → list[GameSystemUnit]
2. Store → persist job
3. BuildQueue → execute units in parallel batches
4. Each unit → UnitBuilder.build() → verifier → patch loop → Gate if needed
5. After all units approved → GameStitcher / game_stitcher_mmo.py → ZIP output
6. maybe_harvest_skill → post-build skill harvesting
"""
from __future__ import annotations

import asyncio
import io
import json
import os
from core.paths import DATA_ROOT
import time
import uuid
import zipfile
from pathlib import Path
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, BackgroundTasks, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from conductor.decomposer import GameDecomposer, GameSystemUnit
from conductor.models import GameBuildJob, UnitState
from conductor.state import Store
from conductor.queue import BuildQueue
from conductor.builder import UnitBuilder
from conductor.gate import Gate
from conductor.registry import ContractRegistry
from conductor.orchestrator_client import OrchestratorClient
from core.game_stitcher import GameStitcher
from core.game_stitcher_mmo import stitch_project as stitch_mmo_project
from core.skill_harvester import maybe_harvest_skill
from core.gdd_context import load_gdd_context

router = APIRouter(prefix="/game/conductor/v2", tags=["Game Conductor v2"])

# ── In-memory + SQLite store ───────────────────────────────────────────────────

_conductor_jobs: Dict[str, Dict[str, Any]] = {}

_DB_PATH = Path(os.getenv("PROSPER_WORKSPACE_DIR", DATA_ROOT)) / "conductor_v2_jobs.db"
_db_lock = asyncio.Lock()


async def _init_db() -> None:
    _DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    import sqlite3
    async with _db_lock:
        con = sqlite3.connect(str(_DB_PATH))
        con.execute("""
            CREATE TABLE IF NOT EXISTS conductor_v2_jobs (
                job_id    TEXT PRIMARY KEY,
                title     TEXT,
                platform  TEXT,
                status    TEXT,
                snapshot  TEXT,
                created_at REAL,
                updated_at REAL
            )
        """)
        con.commit()
        con.close()


async def _persist_job(job: Dict[str, Any]) -> None:
    try:
        import json as _json
        snap = {k: v for k, v in job.items() if k != "_zip"}
        async with _db_lock:
            import sqlite3
            con = sqlite3.connect(str(_DB_PATH))
            con.execute("""
                INSERT OR REPLACE INTO conductor_v2_jobs
                  (job_id, title, platform, status, snapshot, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (
                job["id"], job.get("title", ""), job.get("platform", ""),
                job.get("status", ""), _json.dumps(snap, default=str),
                job.get("started_at", time.time()), time.time(),
            ))
            con.commit()
            con.close()
    except Exception:
        pass  # never crash the build loop over persistence


async def _load_jobs_from_db() -> None:
    try:
        if not _DB_PATH.exists():
            return
        import json as _json
        async with _db_lock:
            import sqlite3
            con = sqlite3.connect(str(_DB_PATH))
            rows = con.execute(
                "SELECT job_id, snapshot FROM conductor_v2_jobs ORDER BY created_at DESC LIMIT 200"
            ).fetchall()
            con.close()
        for job_id, snap_str in rows:
            try:
                job = _json.loads(snap_str)
                _conductor_jobs[job_id] = job
            except Exception:
                pass
    except Exception:
        pass


try:
    asyncio.create_task(_init_db())
    asyncio.create_task(_load_jobs_from_db())
except Exception:
    pass


# ── Request / Response models ──────────────────────────────────────────────────

class ConductorV2StartRequest(BaseModel):
    title: str
    description: str
    platform: str = "phaser+js"
    genre: str = "shooter"
    multiplayer: bool = False
    max_players: int = 4
    extra_systems: List[str] = []
    gdd_id: Optional[str] = None


class ConductorV2StartResponse(BaseModel):
    job_id: str
    system_count: int
    systems: List[Dict[str, Any]]
    message: str


# ── Routes ─────────────────────────────────────────────────────────────────────

@router.post("/start", response_model=ConductorV2StartResponse)
async def start_conductor_v2_job(req: ConductorV2StartRequest, background_tasks: BackgroundTasks):
    job_id = str(uuid.uuid4())[:8]

    # Inject GDD context into description if gdd_id provided
    description = req.description
    gdd_context = load_gdd_context(req.gdd_id)
    if gdd_context:
        description = gdd_context + "\n\n=== USER PROMPT ===\n\n" + description

    # Decompose first so we can return the plan immediately
    decomposer = GameDecomposer()
    decomposed = await decomposer.decompose(
        title=req.title,
        description=description,
        platform=req.platform,
        genre=req.genre,
        multiplayer=req.multiplayer,
        max_players=req.max_players,
        extra_systems=req.extra_systems,
    )
    systems = decomposed if isinstance(decomposed, list) else decomposed[0]
    frontend_plan = {} if not isinstance(decomposed, tuple) else decomposed[1]

    job: Dict[str, Any] = {
        "id": job_id,
        "status": "pending",
        "title": req.title,
        "platform": req.platform,
        "genre": req.genre,
        "multiplayer": req.multiplayer,
        "systems": [
            {
                "id": s.id,
                "name": s.title,
                "status": "pending",   # pending | running | done | failed
                "files": {},
                "events": [],
                "started_at": None,
                "ended_at": None,
                "patch_rounds": 0,
                "verify_result": None,
                "vision_score": None,
            }
            for s in systems
        ],
        "events": [],
        "file_tree": {},
        "started_at": time.time(),
        "ended_at": None,
        "error": None,
        "gdd_id": req.gdd_id,
    }
    _conductor_jobs[job_id] = job

    background_tasks.add_task(_run_conductor_v2, job, systems)

    return ConductorV2StartResponse(
        job_id=job_id,
        system_count=len(systems),
        systems=[s.to_dict() for s in systems],
        message=f"Conductor v2 job started — {len(systems)} systems queued",
    )


@router.get("/jobs")
async def list_conductor_v2_jobs():
    return [
        {
            "id": j["id"],
            "title": j["title"],
            "status": j["status"],
            "platform": j["platform"],
            "systems": len(j["systems"]),
            "done": sum(1 for s in j["systems"] if s["status"] == "done"),
            "started_at": j["started_at"],
        }
        for j in sorted(_conductor_jobs.values(), key=lambda x: -x["started_at"])
    ]


@router.get("/{job_id}")
async def get_conductor_v2_job(job_id: str):
    job = _conductor_jobs.get(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    return {
        "id": job["id"],
        "status": job["status"],
        "title": job["title"],
        "platform": job["platform"],
        "genre": job["genre"],
        "multiplayer": job["multiplayer"],
        "systems": [
            {
                "id": s["id"],
                "name": s["name"],
                "status": s["status"],
                "events": s["events"],
                "file_count": len(s["files"]),
                "files": list(s["files"].keys()),
                "patch_rounds": s.get("patch_rounds", 0),
                "verify_result": s.get("verify_result"),
                "vision_score": s.get("vision_score"),
                "started_at": s["started_at"],
                "ended_at": s["ended_at"],
            }
            for s in job["systems"]
        ],
        "events": job["events"],
        "total_files": len(job["file_tree"]),
        "started_at": job["started_at"],
        "ended_at": job["ended_at"],
        "error": job["error"],
    }


@router.get("/{job_id}/download")
async def download_conductor_v2_job(job_id: str):
    job = _conductor_jobs.get(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    if job["status"] != "done":
        raise HTTPException(status_code=400, detail=f"Job status is '{job['status']}', not done")

    buf = io.BytesIO()
    slug = job["title"].lower().replace(" ", "-")
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        for path, content in job["file_tree"].items():
            zf.writestr(f"{slug}/{path}", content)
    buf.seek(0)

    return StreamingResponse(
        buf,
        media_type="application/zip",
        headers={"Content-Disposition": f'attachment; filename="{slug}.zip"'},
    )


# ── Background build task ──────────────────────────────────────────────────────

async def _run_conductor_v2(job: Dict[str, Any], systems: list[GameSystemUnit]):
    def emit(msg: str, detail: str = ""):
        job["events"].append({"time": time.time(), "message": msg, "detail": detail})

    job["status"] = "running"
    await _persist_job(job)
    emit(f"🎮 Starting Conductor v2 build — {len(systems)} systems")

    systems_by_id = {s["id"]: s for s in job["systems"]}
    spec_by_id = {s.id: s for s in systems}
    built_files: Dict[str, Dict[str, str]] = {}  # system_id → {path: content}

    # ── MCP: research mechanics before building ──────────────────────────────
    try:
        from core.mcp_tool_bridge import search_web
        from core.mcp_registry import get_registry as _get_reg
        if _get_reg().is_connected("fetch"):
            emit("🔍 Researching game mechanics via MCP fetch…")
            mechanic_ref = await search_web(
                f"{job['genre']} game {job['platform']} mechanics implementation patterns"
            )
            job["_mcp_mechanic_ref"] = mechanic_ref[:2000]
    except Exception:
        pass  # research is best-effort

    # ── Set up conductor components ──────────────────────────────────────────
    workspace_root = Path(os.getenv("PROSPER_WORKSPACE_DIR", DATA_ROOT))
    store = Store(workspace_root / "conductor_state.db")
    registry = ContractRegistry(workspace_root / "projects" / job["id"] / "contracts")
    client = OrchestratorClient()
    builder = UnitBuilder(client)
    gate = Gate(interactive=False)  # non-interactive for API
    queue = BuildQueue(
        plan=_make_plan(job, systems),
        store=store,
        registry=registry,
        builder=builder,
        gate=gate,
        workspace_root=workspace_root,
    )

    try:
        # Execute the build queue
        results = await queue.drive(on_event=_make_event_emitter(job, emit), parallel=True)

        # Check if any unit failed
        failed = [r for r in results if r.state in (UnitState.FAILED, UnitState.REJECTED)]
        if failed:
            job["status"] = "failed"
            job["error"] = f"{len(failed)} unit(s) failed"
            job["ended_at"] = time.time()
            await _persist_job(job)
            emit(f"❌ Build failed: {job['error']}")
            return

        # Merge all systems
        emit("🔀 Merging all systems into final codebase…")
        system_outputs = [
            {
                "system_id": s["id"],
                "name": s["name"],
                "platform_layer": spec_by_id[s["id"]].platform_layer if s["id"] in spec_by_id else "shared",
                "files": s["files"],
            }
            for s in job["systems"]
        ]

        if job.get("multiplayer"):
            stitch_result = await stitch_mmo_project(
                spec=_make_gdd_spec(job, systems),
                backend=None,  # will be populated from system_outputs
                godot=None,
                ui_plan=None,
                balance=None,
                economy=None,
                assets=None,
            )
            file_tree = stitch_result.manifest
        else:
            stitcher = GameStitcher(_make_game_spec(job, systems), {}, str(workspace_root / "projects" / job["id"]))
            # GameStitcher expects a dict of files - we need to flatten system outputs
            all_files = {}
            for s in job["systems"]:
                all_files.update(s["files"])
            file_tree = await stitcher.stitch(
                system_outputs=system_outputs,
                title=job["title"],
                platform=job["platform"],
                multiplayer=job["multiplayer"],
            )

        job["file_tree"] = file_tree

        # ── MCP: write output files to filesystem via MCP server ─────────────
        try:
            from core.mcp_tool_bridge import write_file as _mcp_write
            from core.mcp_registry import get_registry as _get_reg2
            if _get_reg2().is_connected("filesystem"):
                slug = job["title"].lower().replace(" ", "-")
                out_dir = f"{DATA_ROOT}/builds/{slug}-{job['id']}"
                emit(f"📁 Writing {len(file_tree)} files to filesystem via MCP…")
                for fpath, content in file_tree.items():
                    await _mcp_write(f"{out_dir}/{fpath}", content)
                job["mcp_output_dir"] = out_dir
                emit(f"✅ Files written to {out_dir}")
        except Exception:
            pass  # filesystem write is best-effort

        total_lines = sum(len(c.splitlines()) for c in file_tree.values())
        emit(
            f"✅ Build complete — {len(file_tree)} files, ~{total_lines:,} lines of code",
            f"Download ready"
        )
        job["status"] = "done"
        job["ended_at"] = time.time()
        await _persist_job(job)

        # ── Skill harvesting ──────────────────────────────────────────────────
        try:
            await maybe_harvest_skill(
                task_type="game_build",
                goal=job.get("description", job["title"]),
                steps=[e["message"] for e in job["events"]],
                result=f"Built {job['title']} ({job['platform']}, {job['genre']}, {len(file_tree)} files)",
            )
        except Exception:
            pass  # non-fatal

    except Exception as e:
        job["status"] = "failed"
        job["error"] = str(e)
        job["ended_at"] = time.time()
        await _persist_job(job)
        emit(f"❌ Conductor v2 failed: {e}")


def _make_plan(job: Dict[str, Any], systems: list[GameSystemUnit]):
    """Create a ProjectPlan for the conductor queue."""
    from conductor.models import ProjectPlan, ProjectSpec, Unit, UnitKind
    units = [s.to_unit() for s in systems]
    spec = ProjectSpec(
        id=job["id"],
        title=job["title"],
        one_liner=job.get("description", "")[:100],
        description=job.get("description", ""),
        constraints=[],
        target_stack={"platform": job["platform"], "genre": job["genre"]},
    )
    return ProjectPlan(spec=spec, units=units)


def _make_game_spec(job: Dict[str, Any], systems: list[GameSystemUnit]) -> Dict[str, Any]:
    """Create game spec for stitcher."""
    return {
        "title": job["title"],
        "platform": job["platform"],
        "genre": job["genre"],
        "multiplayer": job["multiplayer"],
        "description": job.get("description", ""),
    }


def _make_gdd_spec(job: Dict[str, Any], systems: list[GameSystemUnit]):
    """Create GDD spec for MMO stitcher."""
    from core.gdd_parser import GDDBuildSpec
    return GDDBuildSpec(
        title=job["title"],
        genre=job["genre"],
        description=job.get("description", ""),
    )


def _make_event_emitter(job: Dict[str, Any], emit_fn):
    """Create event emitter that updates both job events and persists."""
    def emitter(ev):
        # Add to job events
        job["events"].append({
            "time": time.time(),
            "kind": ev.kind,
            "payload": ev.payload,
        })
        # Update system status if applicable
        if ev.unit_id and ev.unit_id in [s["id"] for s in job["systems"]]:
            sys_job = next(s for s in job["systems"] if s["id"] == ev.unit_id)
            if ev.kind == "unit.start":
                sys_job["status"] = "running"
                sys_job["started_at"] = time.time()
            elif ev.kind == "unit.built":
                sys_job["status"] = "done"
                sys_job["ended_at"] = time.time()
                sys_job["files"] = {f: "" for f in ev.payload.get("files_changed", [])}
            elif ev.kind in ("unit.failed", "unit.rejected"):
                sys_job["status"] = "failed"
                sys_job["ended_at"] = time.time()
            elif ev.kind == "unit.patch_round":
                sys_job["patch_rounds"] = ev.payload.get("round", 0)
            elif ev.kind == "unit.verify_result":
                sys_job["verify_result"] = ev.payload.get("summary")
                sys_job["vision_score"] = ev.payload.get("vision_score")

    return emitter
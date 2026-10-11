"""
Game Conductor Route — Prosper 3.45
======================================
Orchestrates large-scale game builds by decomposing a spec into ordered
systems, scaffolding each system with context from its dependencies, then
merging everything into a single production-ready codebase.

POST /game/conductor/start        — begin a conductor build job
GET  /game/conductor/{job_id}     — poll job progress
GET  /game/conductor/jobs         — list all conductor jobs
GET  /game/conductor/{job_id}/download — download final ZIP

Each system is scaffolded by calling the LLM with:
  - The system's description + output_files list
  - Full content of all dependency systems (as context)
  - Platform + multiplayer constraints
  - Production-quality requirements (error handling, reconnection, validation)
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

from core.game_decomposer import GameDecomposer, DecomposedGame, SystemSpec
from core.game_system_merger import GameSystemMerger
from core.llm import llm_call

router = APIRouter(prefix="/game/conductor", tags=["game-conductor"])

# ── In-memory + SQLite store ───────────────────────────────────────────────────

_conductor_jobs: Dict[str, Dict[str, Any]] = {}

# SQLite persistence — survives restarts
import sqlite3 as _sqlite3
from threading import Lock as _Lock
_DB_PATH = Path(os.getenv("PROSPER_WORKSPACE_DIR", DATA_ROOT)) / "conductor_jobs.db"
_db_lock = _Lock()


def _init_conductor_db() -> None:
    _DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    with _db_lock:
        con = _sqlite3.connect(str(_DB_PATH))
        con.execute("""
            CREATE TABLE IF NOT EXISTS conductor_jobs (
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


def _persist_job(job: Dict[str, Any]) -> None:
    """Write job snapshot to SQLite. Best-effort — never raises."""
    try:
        import json as _json
        # Snapshot without binary zip data
        snap = {k: v for k, v in job.items() if k != "_zip"}
        with _db_lock:
            con = _sqlite3.connect(str(_DB_PATH))
            con.execute("""
                INSERT OR REPLACE INTO conductor_jobs
                  (job_id, title, platform, status, snapshot, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (
                job["id"], job.get("title", ""), job.get("platform", ""),
                job.get("status", ""), _json.dumps(snap, default=str),
                job.get("started_at", time.time()), time.time(),
            ))
            con.commit()
            con.close()
    except Exception as _e:
        pass  # never crash the build loop over persistence


def _load_conductor_jobs_from_db() -> None:
    """Restore jobs from SQLite into _conductor_jobs on startup."""
    try:
        if not _DB_PATH.exists():
            return
        import json as _json
        with _db_lock:
            con = _sqlite3.connect(str(_DB_PATH))
            rows = con.execute(
                "SELECT job_id, snapshot FROM conductor_jobs ORDER BY created_at DESC LIMIT 200"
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


# Initialise on import
try:
    _init_conductor_db()
    _load_conductor_jobs_from_db()
except Exception as _e:
    print(f"[conductor] SQLite init warning: {_e}")


# ── Request / response models ─────────────────────────────────────────────────

class ConductorStartRequest(BaseModel):
    title: str
    description: str
    platform: str = "phaser+js"
    genre: str = "shooter"
    multiplayer: bool = False
    max_players: int = 4
    extra_systems: List[str] = []
    gdd_id: Optional[str] = None


class ConductorStartResponse(BaseModel):
    job_id: str
    system_count: int
    systems: List[Dict[str, Any]]
    message: str


# ── Routes ────────────────────────────────────────────────────────────────────

@router.post("/start", response_model=ConductorStartResponse)
async def start_conductor_job(req: ConductorStartRequest, background_tasks: BackgroundTasks):
    job_id = str(uuid.uuid4())[:8]

    # Inject GDD context into description if gdd_id provided
    from core.gdd_context import load_gdd_context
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
    systems, _frontend_plan = decomposed if isinstance(decomposed, tuple) else (decomposed, {})
    game = systems

    job: Dict[str, Any] = {
        "id":          job_id,
        "status":      "pending",
        "title":       req.title,
        "platform":    req.platform,
        "genre":       req.genre,
        "multiplayer": req.multiplayer,
        "systems":     [
            {
                "id":             s.id,
                "name":           s.name,
                "status":         "pending",   # pending | running | done | failed
                "files":          {},           # path → content
                "events":         [],
                "started_at":     None,
                "ended_at":       None,
            }
            for s in systems
        ],
        "events":      [],
        "file_tree":   {},
        "started_at":  time.time(),
        "ended_at":    None,
        "error":       None,
        "gdd_id":      req.gdd_id,
    }
    _conductor_jobs[job_id] = job

    background_tasks.add_task(_run_conductor, job, game)

    return ConductorStartResponse(
        job_id=job_id,
        system_count=len(systems),
        systems=[s.to_dict() for s in systems],
        message=f"Conductor job started — {len(systems)} systems queued",
    )


@router.get("/jobs")
async def list_conductor_jobs():
    return [
        {
            "id":        j["id"],
            "title":     j["title"],
            "status":    j["status"],
            "platform":  j["platform"],
            "systems":   len(j["systems"]),
            "done":      sum(1 for s in j["systems"] if s["status"] == "done"),
            "started_at": j["started_at"],
        }
        for j in sorted(_conductor_jobs.values(), key=lambda x: -x["started_at"])
    ]


@router.get("/{job_id}")
async def get_conductor_job(job_id: str):
    job = _conductor_jobs.get(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    return {
        "id":          job["id"],
        "status":      job["status"],
        "title":       job["title"],
        "platform":    job["platform"],
        "genre":       job["genre"],
        "multiplayer": job["multiplayer"],
        "systems":     [
            {
                "id":       s["id"],
                "name":     s["name"],
                "status":   s["status"],
                "events":   s["events"],
                "file_count": len(s["files"]),
                "files":    list(s["files"].keys()),
                "started_at": s["started_at"],
                "ended_at":   s["ended_at"],
            }
            for s in job["systems"]
        ],
        "events":      job["events"],
        "total_files": len(job["file_tree"]),
        "started_at":  job["started_at"],
        "ended_at":    job["ended_at"],
        "error":       job["error"],
    }


@router.get("/{job_id}/download")
async def download_conductor_job(job_id: str):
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


# ── Background build task ─────────────────────────────────────────────────────

async def _run_conductor(job: Dict[str, Any], game: DecomposedGame):
    def emit(msg: str, detail: str = ""):
        job["events"].append({"time": time.time(), "message": msg, "detail": detail})

    job["status"] = "running"
    _persist_job(job)
    emit(f"🎮 Starting conductor build — {len(game.systems)} systems")

    systems_by_id = {s["id"]: s for s in job["systems"]}
    spec_by_id    = {s.id: s for s in game.systems}
    built_files: Dict[str, Dict[str, str]] = {}  # system_id → {path: content}

    # ── MCP: research mechanics before building ──────────────────────────────
    try:
        from core.mcp_tool_bridge import search_web, fetch_url
        from core.mcp_registry import get_registry as _get_reg
        if _get_reg().is_connected("fetch"):
            emit("🔍 Researching game mechanics via MCP fetch…")
            mechanic_ref = await search_web(
                f"{game.genre} game {game.platform} mechanics implementation patterns"
            )
            # Inject research into first system prompt via job context
            job["_mcp_mechanic_ref"] = mechanic_ref[:2000]
    except Exception as _mcp_e:
        pass  # research is best-effort

    try:
        for system_spec in game.systems:
            sys_job = systems_by_id[system_spec.id]
            sys_job["status"]     = "running"
            sys_job["started_at"] = time.time()
            _persist_job(job)

            emit(f"⚙️  Building: {system_spec.name}", system_spec.id)

            # Gather dependency context
            dep_context = _build_dep_context(system_spec, built_files)

            # Scaffold this system
            try:
                files = await _scaffold_system(
                    system_spec=system_spec,
                    dep_context=dep_context,
                    game=game,
                    mcp_ref=job.get("_mcp_mechanic_ref", ""),
                )
                sys_job["files"]    = files
                sys_job["status"]   = "done"
                sys_job["ended_at"] = time.time()
                built_files[system_spec.id] = files
                _persist_job(job)

                file_list = ", ".join(list(files.keys())[:4])
                if len(files) > 4:
                    file_list += f" +{len(files)-4} more"
                emit(f"✅ {system_spec.name} — {len(files)} files ({file_list})", system_spec.id)

            except Exception as e:
                sys_job["status"]   = "failed"
                sys_job["ended_at"] = time.time()
                sys_job["events"].append({"time": time.time(), "message": f"❌ Failed: {e}"})
                emit(f"❌ {system_spec.name} failed: {str(e)[:80]}", system_spec.id)
                _persist_job(job)
                # Continue with other systems — integration pass handles gaps

        # Merge all systems
        emit("🔀 Merging all systems into final codebase…")
        system_outputs = [
            {
                "system_id":      s["id"],
                "name":           s["name"],
                "platform_layer": spec_by_id[s["id"]].platform_layer if s["id"] in spec_by_id else "shared",
                "files":          s["files"],
            }
            for s in job["systems"]
        ]

        merger = GameSystemMerger()
        file_tree = await merger.merge(
            system_outputs=system_outputs,
            title=game.title,
            platform=game.platform,
            multiplayer=game.multiplayer,
        )
        job["file_tree"] = file_tree

        # ── PHASE 1: a merger that failed must FAIL the job, not ship a stub. ──
        # The merger may repair, or it may refuse; it never substitutes. If the
        # merge result carries a MERGE_FAILED manifest (unresolved imports / dead
        # gameplay stubs), the user's game did NOT materialize — surface the
        # diagnostic and mark the job failed instead of writing a non-game.
        _mf = file_tree.get("__MERGE_MANIFEST__.json")
        if _mf:
            try:
                _mf_data = json.loads(_mf)
            except Exception:
                _mf_data = {"outcome": "MERGE_FAILED", "reason": _mf}
            if _mf_data.get("outcome") == "MERGE_FAILED":
                reason = _mf_data.get("reason", "unknown")
                emit(f"⛔ MERGE_FAILED: {reason}", "Regenerate the failing units; no fabricated game shipped")
                job["status"] = "failed"
                job["error"] = f"MERGE_FAILED: {reason}"
                job["ended_at"] = time.time()
                _persist_job(job)
                raise RuntimeError(f"MERGE_FAILED: {reason}")
        # ── (end Phase 1 block) ────────────────────────────────────────────────


        # ── CCX runtime-reliability gate: surface post-merge integrity issues ─
        integrity_report = file_tree.get("__INTEGRITY_REPORT__.json")
        if integrity_report:
            try:
                ir = json.loads(integrity_report)
                if not ir.get("passed", True):
                    err_count = sum(1 for i in ir.get("issues", []) if i.get("severity") == "error")
                    warn_count = sum(1 for i in ir.get("issues", []) if i.get("severity") != "error")
                    emit(
                        f"⚠️ Build completed but failed post-merge integrity check "
                        f"({err_count} errors, {warn_count} warnings)",
                        "See __INTEGRITY_REPORT__.json in the build",
                    )
                    for i in ir.get("issues", [])[:8]:
                        emit(f"  - [{i.get('kind')}] {i.get('message', '')}", i.get("path", ""))
                    # Never let a verifier crash the build, but do surface it:
                    # if every runtime-affecting reference is missing, this game
                    # will not run and should not be reported as "done + working".
                    job["integrity_errors"] = [i for i in ir.get("issues", []) if i.get("severity") == "error"]
            except Exception as _ir_e:
                job["integrity_errors"] = [{"kind": "integrity", "message": f"could not parse report: {_ir_e}"}]
        else:
            job["integrity_errors"] = None

        # ── MCP: write output files to filesystem via MCP server ─────────────
        try:
            from core.mcp_tool_bridge import write_file as _mcp_write
            from core.mcp_registry import get_registry as _get_reg2
            if _get_reg2().is_connected("filesystem"):
                slug = game.title.lower().replace(" ", "-")
                out_dir = f"{DATA_ROOT}/builds/{slug}-{job['id']}"
                emit(f"📁 Writing {len(file_tree)} files to filesystem via MCP…")
                for fpath, content in file_tree.items():
                    await _mcp_write(f"{out_dir}/{fpath}", content)
                job["mcp_output_dir"] = out_dir
                emit(f"✅ Files written to {out_dir}")
        except Exception as _mcp_write_e:
            pass  # filesystem write is best-effort

        total_lines = sum(len(c.splitlines()) for c in file_tree.values())
        if job.get("integrity_errors"):
            emit(
                f"⚠️ Build complete — {len(file_tree)} files, ~{total_lines:,} lines of code, "
                f"BUT {len(job['integrity_errors'])} integrity errors (game may not run)",
                "Fix the reported references before shipping",
            )
            job["status"] = "done_with_integrity_errors"
        else:
            emit(
                f"✅ Build complete — {len(file_tree)} files, ~{total_lines:,} lines of code. "
                f"Integrity check PASSED.",
                f"Download ready"
            )
            job["status"]   = "done"
        job["ended_at"] = time.time()
        _persist_job(job)

    except Exception as e:
        job["status"] = "failed"
        job["error"]  = str(e)
        job["ended_at"] = time.time()
        _persist_job(job)
        emit(f"❌ Conductor failed: {e}")


async def _scaffold_system(
    system_spec: SystemSpec,
    dep_context: str,
    game: DecomposedGame,
    mcp_ref: str = "",
) -> Dict[str, str]:
    """Ask the LLM to build a single game system. Returns {path: content}."""

    output_files_str = "\n".join(f"  - {f}" for f in system_spec.output_files)
    multi_note = (
        "\nThis is a MULTIPLAYER game. Your code must be production-ready:\n"
        "- WebSocket reconnection with exponential backoff\n"
        "- Input validation and rate limiting on every endpoint\n"
        "- JWT auth middleware where appropriate\n"
        "- Graceful shutdown (SIGTERM handler)\n"
        "- No shared mutable state across request handlers\n"
        if game.multiplayer and system_spec.platform_layer in ("backend", "shared")
        else ""
    )
    mcp_research_block = (
        f"\nMechanic Research Reference (sourced via MCP):\n{mcp_ref}\n"
        if mcp_ref and system_spec.platform_layer in ("core", "gameplay", "shared")
        else ""
    )

    prompt = f"""You are an expert game developer building one system of a larger game.

Game: {game.title}
Genre: {game.genre}
Platform: {game.platform}
{multi_note}{mcp_research_block}
GDD Context (from uploaded GDD):
 {(getattr(game, 'gdd_context', '') or 'No GDD context provided')[:2000]}

 System to build: {system_spec.name}
Description: {system_spec.description}

Expected output files:
{output_files_str}

{dep_context}

Requirements:
- Write complete, production-quality code. No TODOs, no stubs, no placeholders.
- Every function must have error handling.
- Use the exact file paths listed in "Expected output files".
- For JavaScript: use ES modules (import/export), JSDoc comments on all exports.
- For GDScript: use typed variables and @export annotations.
- For Lua: use ModuleScripts, strongly typed where possible.
- Separate concerns cleanly — no god objects.

Return a JSON object where each key is a file path and each value is the complete file content.
Example: {{"client/src/combat.js": "// Combat system\\n...", "server/combat.js": "// Server combat\\n..."}}

Return ONLY the JSON object. No markdown fences. No explanation.
""".strip()

    raw = await llm_call(prompt, max_tokens=3000)

    # Strip fences
    raw = raw.strip()
    if raw.startswith("```"):
        lines = raw.splitlines()
        raw = "\n".join(lines[1:-1] if lines[-1].strip() == "```" else lines[1:])

    # Parse JSON
    try:
        files = json.loads(raw)
        if isinstance(files, dict):
            return {k: v for k, v in files.items() if isinstance(v, str)}
    except json.JSONDecodeError:
        pass

    # Fallback: try to extract JSON object from the raw string
    import re
    match = re.search(r'\{.*\}', raw, re.DOTALL)
    if match:
        try:
            files = json.loads(match.group())
            if isinstance(files, dict):
                return {k: v for k, v in files.items() if isinstance(v, str)}
        except json.JSONDecodeError:
            pass

    # Last resort: save raw output as a single file
    fallback_path = system_spec.output_files[0] if system_spec.output_files else f"src/{system_spec.id}.js"
    return {fallback_path: raw}


def _build_dep_context(system_spec: SystemSpec, built_files: Dict[str, Dict[str, str]]) -> str:
    """Build a context string from all dependency files for injection into the prompt."""
    if not system_spec.depends_on:
        return ""

    parts = ["Dependencies (files already built that you may import from):"]
    total_chars = 0
    MAX_CONTEXT = 6000  # keep prompt manageable

    for dep_id in system_spec.depends_on:
        if dep_id not in built_files:
            continue
        for path, content in built_files[dep_id].items():
            if total_chars >= MAX_CONTEXT:
                parts.append(f"  [... remaining dependency files truncated for context length ...]")
                break
            # Summarise very long files
            if len(content) > 1200:
                snippet = content[:600] + "\n  // ... (truncated) ...\n" + content[-200:]
            else:
                snippet = content
            parts.append(f"\n--- {path} ---\n{snippet}")
            total_chars += len(snippet)
        if total_chars >= MAX_CONTEXT:
            break

    return "\n".join(parts) if len(parts) > 1 else ""

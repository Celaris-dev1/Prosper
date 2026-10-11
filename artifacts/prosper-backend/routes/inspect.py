"""
routes/inspect.py — Prosper Inspection Endpoints
=================================================
Tier 1 debugging surfaces:
  POST /inspect/memory          — memory snapshot for a built game
  GET  /inspect/assets/{job_id} — visual index of all generated assets
  POST /inspect/lint            — GDScript linter over built files
  POST /inspect/validate        — full asset format validation
  GET  /inspect/sessions        — list recorded test sessions
  GET  /inspect/session/{id}    — single session detail + difficulty feedback
"""
from __future__ import annotations
import os
from core.paths import DATA_ROOT
from pathlib import Path
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Request
from pydantic import BaseModel

router = APIRouter()

JOBS_DIR = Path(os.getenv("PROSPER_JOBS_DIR", f"{DATA_ROOT}/prosper_jobs"))


# ── Request models ────────────────────────────────────────────────────────────

class MemoryRequest(BaseModel):
    job_id: Optional[str] = None
    project_dir: Optional[str] = None
    platform: str = "godot+gdscript"

class LintRequest(BaseModel):
    job_id: Optional[str] = None
    files: Optional[Dict[str, str]] = None   # path→content, or derive from job

class ValidateRequest(BaseModel):
    job_id: Optional[str] = None
    project_dir: Optional[str] = None


# ── Helpers ───────────────────────────────────────────────────────────────────

def _job_dir(job_id: str) -> Optional[str]:
    """Resolve the project directory for a job_id."""
    candidate = JOBS_DIR / job_id
    if candidate.exists(): return str(candidate)
    # Fallback: scan for subdirs named by job_id
    for d in JOBS_DIR.glob(f"**/{job_id}"):
        if d.is_dir(): return str(d)
    return None

def _load_job_files(job_id: str) -> Dict[str, str]:
    """Read all .gd / .js / .py files from a job directory into a dict."""
    d = _job_dir(job_id)
    if not d: return {}
    root = Path(d); files = {}
    for f in root.rglob("*"):
        if f.is_file() and f.suffix in (".gd", ".gdshader", ".js", ".ts", ".py", ".lua"):
            try: files[str(f.relative_to(root))] = f.read_text(encoding="utf-8", errors="replace")
            except: pass
    return files


# ── Endpoints ─────────────────────────────────────────────────────────────────

@router.post("/memory", summary="Capture memory snapshot for a built game")
async def memory_snapshot(req: MemoryRequest, request: Request):
    from core.memory_inspector import MemoryInspector
    project_dir = req.project_dir or (req.job_id and _job_dir(req.job_id)) or ""
    inspector = MemoryInspector(platform=req.platform)
    snap = await inspector.capture(project_dir=project_dir)
    return snap.to_dict()


@router.get("/assets/{job_id}", summary="Visual index of all generated game assets")
async def asset_index(job_id: str):
    d = _job_dir(job_id)
    if not d:
        return {"error": f"Job {job_id!r} not found", "assets": []}
    root = Path(d); assets = []
    image_exts = {".png", ".jpg", ".jpeg", ".webp", ".svg"}
    audio_exts = {".wav", ".mp3", ".ogg"}
    script_exts = {".gd", ".js", ".ts", ".py", ".lua", ".cs"}
    scene_exts  = {".tscn", ".scn", ".tres"}
    for f in sorted(root.rglob("*")):
        if not f.is_file(): continue
        ext = f.suffix.lower()
        assets.append({
            "path":     str(f.relative_to(root)),
            "name":     f.name,
            "ext":      ext,
            "size_kb":  round(f.stat().st_size / 1024, 1),
            "category": ("image"  if ext in image_exts  else
                         "audio"  if ext in audio_exts  else
                         "script" if ext in script_exts else
                         "scene"  if ext in scene_exts  else "other"),
        })
    by_cat: Dict[str, int] = {}
    for a in assets: by_cat[a["category"]] = by_cat.get(a["category"], 0) + 1
    return {"job_id": job_id, "total": len(assets), "by_category": by_cat, "assets": assets}


@router.post("/lint", summary="GDScript linter over built game files")
async def lint_game(req: LintRequest):
    from core.gdscript_linter import lint_files, lint_summary
    files = req.files or (req.job_id and _load_job_files(req.job_id)) or {}
    if not files:
        return {"error": "No files to lint — provide job_id or files map"}
    results = lint_files(files)
    return lint_summary(results)


@router.post("/validate", summary="Asset format validation for a built game")
async def validate_assets(req: ValidateRequest):
    from core.asset_validator import validate_project
    project_dir = req.project_dir or (req.job_id and _job_dir(req.job_id)) or ""
    if not project_dir:
        return {"error": "Provide project_dir or job_id"}
    return validate_project(project_dir).to_dict()


@router.get("/sessions", summary="List recorded test sessions")
async def list_sessions(job_id: Optional[str] = None):
    from core.session_recorder import list_sessions as _ls
    return {"sessions": _ls(job_id=job_id)}


@router.get("/session/{session_id}", summary="Single session detail + difficulty feedback")
async def get_session(session_id: str):
    from core.session_recorder import load_session
    data = load_session(session_id)
    if not data: return {"error": f"Session {session_id!r} not found"}
    return data

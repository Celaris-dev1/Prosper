"""
routes/perf.py — Prosper Performance Profiling Endpoints
=========================================================
  POST /perf/phaser         — collect FPS/draw-call samples from Puppeteer session
  POST /perf/godot          — run Godot headless profiling + parse CSV
  POST /perf/regression     — compare current report vs baseline, return flags
  GET  /perf/baseline/{id}  — retrieve stored baseline for a job
  POST /perf/baseline/{id}  — store current report as baseline for a job
"""
from __future__ import annotations
import json, os
from core.paths import DATA_ROOT
from pathlib import Path
from typing import Any, Dict, Optional

from fastapi import APIRouter, Request
from pydantic import BaseModel

router = APIRouter()
BASELINE_DIR = Path(os.getenv("PROSPER_DATA_DIR", DATA_ROOT)) / "perf_baselines"
BASELINE_DIR.mkdir(parents=True, exist_ok=True)


class PhaserPerfRequest(BaseModel):
    puppeteer_session_id: str
    duration_s: float = 8.0

class GodotPerfRequest(BaseModel):
    project_dir: str
    duration_s: float = 10.0

class RegressionRequest(BaseModel):
    job_id: str
    current_report: Dict[str, Any]


@router.post("/phaser", summary="Collect FPS + draw-call perf from Puppeteer session")
async def phaser_perf(req: PhaserPerfRequest):
    from core.perf_profiler import collect_phaser_perf
    report = await collect_phaser_perf(req.puppeteer_session_id, req.duration_s)
    return report.to_dict()


@router.post("/godot", summary="Run Godot headless profiling and return report")
async def godot_perf(req: GodotPerfRequest):
    from core.perf_profiler import collect_godot_perf
    report = await collect_godot_perf(req.project_dir, req.duration_s)
    return report.to_dict()


@router.post("/regression", summary="Compare perf report vs stored baseline")
async def perf_regression(req: RegressionRequest):
    from core.perf_profiler import PerfReport, PerfSample, detect_regression
    baseline_path = BASELINE_DIR / f"{req.job_id}.json"
    if not baseline_path.exists():
        return {"flags": [], "note": "No baseline stored yet — POST /perf/baseline/{job_id} first"}
    with open(baseline_path) as f: baseline = json.load(f)
    # Reconstruct a thin PerfReport from the dict
    report = PerfReport(platform=req.current_report.get("platform",""))
    report.samples = []  # samples not needed for regression check, use aggregates
    report.samples.append(PerfSample(
        timestamp_ms=0,
        fps=req.current_report.get("avg_fps", 0),
        frame_time_ms=req.current_report.get("avg_frame_ms", 0),
        memory_mb=req.current_report.get("peak_memory_mb", 0),
    ))
    flags = detect_regression(report, baseline)
    return {"flags": flags, "baseline": baseline, "current": req.current_report}


@router.get("/baseline/{job_id}", summary="Get stored perf baseline for a job")
async def get_baseline(job_id: str):
    path = BASELINE_DIR / f"{job_id}.json"
    if not path.exists(): return {"error": f"No baseline for job {job_id!r}"}
    with open(path) as f: return json.load(f)


@router.post("/baseline/{job_id}", summary="Store current perf report as new baseline")
async def set_baseline(job_id: str, report: Dict[str, Any]):
    path = BASELINE_DIR / f"{job_id}.json"
    with open(path, "w") as f: json.dump(report, f, indent=2)
    return {"stored": True, "job_id": job_id}

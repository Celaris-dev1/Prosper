"""
routes/regression.py — Regression Testing Endpoints
  POST /regression/record        — persist a patch round's test results
  GET  /regression/report/{id}   — full regression report for a job
  GET  /regression/regressions/{id} — mechanics that regressed
  GET  /regression/flaky/{id}    — flaky test list
  POST /regression/rerun/{id}    — re-run a test step 3x, report pass rate
"""
from __future__ import annotations
from typing import Any, Dict, List, Optional
from fastapi import APIRouter, Request
from pydantic import BaseModel

router = APIRouter()

class RecordRequest(BaseModel):
    job_id: str
    patch_round: int
    test_results: List[Dict[str, Any]]
    perf_report: Optional[Dict[str, Any]] = None
    files_changed: Optional[List[str]] = None

@router.post("/record")
async def record_results(req: RecordRequest):
    from core.regression_tracker import record_patch_results
    record_patch_results(req.job_id, req.patch_round, req.test_results,
                         req.perf_report, req.files_changed)
    return {"recorded": True, "job_id": req.job_id, "patch_round": req.patch_round}

@router.get("/report/{job_id}")
async def regression_report(job_id: str):
    from core.regression_tracker import build_regression_report
    return build_regression_report(job_id)

@router.get("/regressions/{job_id}")
async def get_regressions(job_id: str):
    from core.regression_tracker import detect_regressions
    return {"job_id": job_id, "regressions": detect_regressions(job_id)}

@router.get("/flaky/{job_id}")
async def get_flaky(job_id: str, min_runs: int = 3):
    from core.regression_tracker import detect_flaky
    return {"job_id": job_id, "flaky_tests": detect_flaky(job_id, min_runs)}

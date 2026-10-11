"""
Inspector — Phase 8: Developer Ergonomics V28
==============================================
Per-subsystem deep-dive endpoints:
GET /inspect/llm         - recent calls, latency histogram, token distribution
GET /inspect/budget      - all active jobs + their spend
GET /inspect/learner     - domain trust table, contradiction list
GET /inspect/foreman     - wave-by-wave build timeline for current job
GET /inspect/api-trust   - external API trust scores
GET /inspect/deadlocks   - current deadlock wait-for graph
GET /inspect/throttle    - outbound throttle state (V28)
"""
from __future__ import annotations
import time
from core.paths import DATA_ROOT
from typing import Optional

from fastapi import APIRouter, Request

router = APIRouter()


@router.get("/llm", summary="LLM call inspector")
async def inspect_llm(limit: int = 50):
    from core import tracer, response_cache
    spans     = tracer.recent_spans(limit=limit * 3, service="orchestrator")
    llm_spans = [s for s in spans if s.get("name", "").startswith("llm.")][:limit]
    durations = [s.get("duration_ms", 0) for s in llm_spans if s.get("duration_ms")]
    tokens    = [s.get("attrs", {}).get("tokens_used", 0) for s in llm_spans]
    return {
        "recent_calls": llm_spans,
        "stats": {
            "total_sampled":  len(llm_spans),
            "avg_latency_ms": round(sum(durations) / max(1, len(durations)), 1),
            "max_latency_ms": max(durations, default=0),
            "total_tokens":   sum(tokens),
            "avg_tokens":     round(sum(tokens) / max(1, len(tokens)), 0),
        },
        "cache": response_cache.stats(),
    }


@router.get("/budget", summary="Per-job budget inspector")
async def inspect_budget(request: Request):
    from core import budget as bmod
    jobs = []
    try:
        for job_id, tracker in bmod._trackers.items():
            jobs.append({
                "job_id":          job_id,
                "calls":           tracker.calls,
                "tokens":          tracker.tokens,
                "cost_estimate":   bmod.cost_usd_estimate(job_id),
                "budget_pressure": round(bmod.budget_pressure(job_id), 3),
                "calls_remaining": max(0, bmod.MAX_CALLS_PER_JOB - tracker.calls)
                                   if bmod.MAX_CALLS_PER_JOB else None,
            })
    except Exception:
        pass
    return {"active_jobs": len(jobs), "jobs": jobs}


@router.get("/learner", summary="Learning subsystem inspector")
async def inspect_learner():
    contradictions = []
    domain_corrections = []
    try:
        from memory import contradiction_resolver
        contradictions = contradiction_resolver.list_unresolved()
    except Exception:
        pass
    try:
        import sqlite3, os
        from pathlib import Path
        db_path = Path(os.getenv("PROSPER_WORKSPACE_DIR", DATA_ROOT)) / "memory_meta.db"
        conn = sqlite3.connect(str(db_path), timeout=5)
        conn.row_factory = sqlite3.Row
        rows = conn.execute(
            "SELECT * FROM domain_trust_corrections ORDER BY adjustment ASC LIMIT 50"
        ).fetchall()
        domain_corrections = [dict(r) for r in rows]
        conn.close()
    except Exception:
        pass
    return {
        "domain_corrections":       domain_corrections,
        "contradictions_pending":   len(contradictions),
        "contradictions":           contradictions[:10],
    }


@router.get("/foreman", summary="Foreman job timeline inspector")
async def inspect_foreman(request: Request):
    try:
        foreman  = request.app.state.foreman
        jobs     = [j.to_dict() for j in foreman.list()]
        metrics  = foreman.metrics.snapshot()
        return {"metrics": metrics, "jobs": jobs[:20]}
    except Exception as e:
        return {"error": str(e), "jobs": []}


@router.get("/api-trust", summary="External API trust scores")
async def inspect_api_trust():
    from core import api_trust
    return {"apis": api_trust.all_scores()}


@router.get("/deadlocks", summary="Current deadlock wait-for graph")
async def inspect_deadlocks():
    from core import deadlock_detector
    return deadlock_detector.graph_snapshot()


@router.get("/throttle", summary="Outbound HTTP throttle state")
async def inspect_throttle():
    from core import outbound_throttle
    return outbound_throttle.stats()

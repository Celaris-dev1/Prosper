"""
Telemetry — Phase 4: Observability
=====================================
GET /telemetry/traces      - recent spans, filterable
GET /telemetry/traces/{id} - full timeline for one trace
GET /telemetry/lineage/{task_id} - parent-child autonomous task chain
GET /telemetry/events      - SSE stream of the event bus
GET /telemetry/stats       - tracer + bus stats combined
"""
from __future__ import annotations
import asyncio
import json
import time
from typing import Optional

from fastapi import APIRouter, Query
from fastapi.responses import StreamingResponse

from core import tracer, event_bus

router = APIRouter()


@router.get("/traces", summary="Recent execution spans")
async def list_traces(
    limit: int = Query(200, le=2000),
    service: Optional[str] = None,
    status: Optional[str] = None,
):
    spans = tracer.recent_spans(limit=limit, service=service, status=status)
    return {"count": len(spans), "spans": spans}


@router.get("/traces/{trace_id}", summary="Full timeline for one trace")
async def get_trace(trace_id: str):
    spans = tracer.get_trace(trace_id)
    if not spans:
        return {"trace_id": trace_id, "spans": [], "warning": "No spans found"}
    spans_sorted = sorted(spans, key=lambda s: s.get("started_at", 0))
    start = spans_sorted[0].get("started_at", 0)
    end   = max(s.get("ended_at") or s.get("started_at", 0) for s in spans_sorted)
    return {
        "trace_id":    trace_id,
        "total_spans": len(spans),
        "duration_ms": round((end - start) * 1000, 1) if end and start else None,
        "spans":       spans_sorted,
    }


@router.get("/lineage/{task_id}", summary="Parent-child task chain for an autonomous task")
async def task_lineage(task_id: str):
    spans = tracer.recent_spans(limit=5000)
    task_spans = [s for s in spans if s.get("attrs", {}).get("task_id") == task_id]
    parent_id = None
    for s in task_spans:
        p = s.get("attrs", {}).get("parent_task_id")
        if p:
            parent_id = p
            break
    return {
        "task_id":   task_id,
        "parent_id": parent_id,
        "spans":     task_spans,
    }


@router.get("/events", summary="SSE stream of system event bus")
async def event_stream(kind: Optional[str] = None):
    q = event_bus.subscribe(pattern=kind or "*")

    async def generator():
        try:
            # Send recent history first
            for evt in event_bus.recent(limit=20, kind_filter=kind):
                yield f"data: {json.dumps(evt)}\n\n"
            while True:
                try:
                    evt = await asyncio.wait_for(q.get(), timeout=15)
                    yield f"data: {json.dumps(evt, default=str)}\n\n"
                except asyncio.TimeoutError:
                    yield "data: {\"kind\":\"ping\"}\n\n"
        finally:
            event_bus.unsubscribe(q)

    return StreamingResponse(generator(), media_type="text/event-stream")


@router.get("/stats", summary="Combined tracer + event bus stats")
async def telemetry_stats():
    return {
        "tracer":    tracer.stats(),
        "event_bus": event_bus.stats(),
        "ts":        time.time(),
    }

"""
/run — Natural Language Goal Runner  (Prosper 3.12)
====================================================
Single endpoint that accepts any plain-English multi-step goal and executes
it autonomously by routing through Prosper's capabilities in sequence.

No /commands needed. Just type what you want done.

Examples:
  "Research trending SaaS ideas, pick the best one, build an MVP, write 3 tweets"
  "Scrape competitor pricing pages and write a comparison blog post"
  "Build a REST API for a todo app with auth, then write launch tweets"

Endpoints:
  POST /run          — start a pipeline run, returns run_id immediately
  GET  /run/jobs     — list all pipeline runs
  GET  /run/{run_id} — poll job status + results
  GET  /run/{run_id}/stream — SSE live progress stream
"""
from __future__ import annotations

import asyncio
import json
import os
import time
import uuid
from typing import Dict, Optional, AsyncGenerator

from fastapi import APIRouter, Request, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from core.secrets import get_prosper_secret_key

from core.intent_router import IntentRouter
from core.llm import llm_call

router = APIRouter()

_JOBS: Dict[str, dict] = {}


class RunRequest(BaseModel):
    goal: str = Field(
        ..., min_length=10, max_length=4000,
        description="Plain-English multi-step goal. No slash commands needed."
    )


class RunJobResponse(BaseModel):
    run_id: str
    status: str
    goal: str
    started_at: float
    ended_at: Optional[float] = None
    steps: list = []
    results: dict = {}
    error: Optional[str] = None
    stream_url: str


def _get_router(request: Request) -> IntentRouter:
    secret = get_prosper_secret_key()
    port = os.getenv("PROSPER_PORT", "8000")
    base_url = f"http://localhost:{port}"
    return IntentRouter(
        base_url=base_url,
        secret=secret,
        llm_call_fn=llm_call,
    )


def _new_job(goal: str) -> dict:
    # Clean up old jobs if we have too many to prevent memory leak
    if len(_JOBS) >= 1000:
        # Find the oldest job by started_at
        oldest_job_id = min(_JOBS, key=lambda rid: _JOBS[rid]["started_at"])
        del _JOBS[oldest_job_id]

    run_id = uuid.uuid4().hex[:12]
    job = {
        "run_id":     run_id,
        "status":     "queued",
        "goal":       goal,
        "started_at": time.time(),
        "ended_at":   None,
        "steps":      [],
        "results":    {},
        "events":     [],
        "error":      None,
    }
    _JOBS[run_id] = job
    return job


async def _execute_job(run_id: str, goal: str, intent_router: IntentRouter):
    job = _JOBS[run_id]
    job["status"] = "running"

    try:
        async for event in intent_router.run(goal):
            job["events"].append(event)

            etype = event.get("event")
            if etype == "decomposed":
                job["steps"] = event.get("steps", [])
            elif etype == "step_done":
                n = event["step"]
                job["results"][str(n)] = event.get("output", "")
            elif etype == "error":
                job["status"] = "failed"
                job["error"] = event.get("error", "Unknown error")
                job["ended_at"] = time.time()
                return
            elif etype == "done":
                job["results"] = event.get("results", job["results"])

        job["status"] = "done"
        job["ended_at"] = time.time()

    except Exception as e:
        job["status"] = "failed"
        job["error"] = str(e)
        job["ended_at"] = time.time()


@router.post(
    "",
    summary="Run any plain-English multi-step goal autonomously",
    response_model=RunJobResponse,
)
async def run_goal(req: RunRequest, request: Request):
    """
    Submit a plain-English goal and Prosper will:
    1. Decompose it into typed steps (research / think / build / write)
    2. Execute each step in sequence, passing context forward
    3. Return all results

    Stream live progress with GET /run/{run_id}/stream
    """
    job = _new_job(req.goal)
    run_id = job["run_id"]
    intent_router = _get_router(request)

    asyncio.create_task(_execute_job(run_id, req.goal, intent_router))

    base_url = str(request.base_url).rstrip("/")
    return RunJobResponse(
        run_id=run_id,
        status=job["status"],
        goal=req.goal,
        started_at=job["started_at"],
        steps=job["steps"],
        results=job["results"],
        stream_url=f"{base_url}/run/{run_id}/stream",
    )


@router.get("/jobs", summary="List all pipeline runs")
async def list_runs():
    jobs = [
        {
            "run_id":     j["run_id"],
            "status":     j["status"],
            "goal":       j["goal"][:120],
            "started_at": j["started_at"],
            "ended_at":   j["ended_at"],
            "step_count": len(j["steps"]),
        }
        for j in reversed(list(_JOBS.values()))
    ]
    return {"jobs": jobs, "count": len(jobs)}


@router.get("/{run_id}", summary="Poll a pipeline run for status and results")
async def get_run(run_id: str, request: Request):
    job = _JOBS.get(run_id)
    if not job:
        raise HTTPException(404, detail=f"Run '{run_id}' not found.")
    base_url = str(request.base_url).rstrip("/")
    return RunJobResponse(
        run_id=run_id,
        status=job["status"],
        goal=job["goal"],
        started_at=job["started_at"],
        ended_at=job["ended_at"],
        steps=job["steps"],
        results=job["results"],
        error=job["error"],
        stream_url=f"{base_url}/run/{run_id}/stream",
    )


@router.get("/{run_id}/stream", summary="SSE live progress for a pipeline run")
async def stream_run(run_id: str):
    """
    Server-Sent Events stream. Connect and receive live step updates:

      data: {"event": "decomposed", "steps": [...]}
      data: {"event": "step_start", "step": 1, "type": "research", "title": "..."}
      data: {"event": "step_done",  "step": 1, "output": "..."}
      data: {"event": "done", "step_count": 4}
      data: [DONE]
    """
    async def event_stream() -> AsyncGenerator[str, None]:
        job = _JOBS.get(run_id)
        if not job:
            yield f"data: {json.dumps({'event': 'error', 'error': 'Run not found'})}\n\n"
            return

        sent = 0
        while True:
            events = job["events"]
            while sent < len(events):
                yield f"data: {json.dumps(events[sent])}\n\n"
                sent += 1

            if job["status"] in ("done", "failed"):
                break

            await asyncio.sleep(1.0)

        events = job["events"]
        while sent < len(events):
            yield f"data: {json.dumps(events[sent])}\n\n"
            sent += 1

        yield "data: [DONE]\n\n"

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )

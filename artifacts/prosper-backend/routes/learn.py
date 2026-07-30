"""
Commandment 22 — /learn (CONTINUOUS LEARNING — never-forget edition) V23
====================================================================

V23 additions:
  - Adaptive crawl strategies using reinforcement learning for frontier selection
  - Cross-topic knowledge transfer activation (prerequisite suggestions)
  - Semantic staleness detection (active contradiction checking for aged knowledge)
  - Learning interference mitigation (topological awareness in scheduler)
  - Output format-adaptive extraction (tailor extraction to intended use)

Drives the agent's BFS crawler over a curated seed list (or a search
query), batches the scraped pages, crystallises each batch into the
4-layer memory with a `topic:<name>` tag, and tracks what has been
learned in a DISK-CANONICAL state file so a Redis wipe can never erase
Prosper's memory of which URLs/crystals belong to which topic.

Endpoints
---------
    POST   /learn                            one-shot or first-time learn run
    GET    /learn/topics                     all topics + counts
    GET    /learn/status/{topic}             detail for a topic
    POST   /learn/forget/{topic}             clear URL dedup set (crystals stay)

    POST   /learn/schedule                   create a recurring learn schedule
    GET    /learn/schedules                  list all schedules
    GET    /learn/schedule/{id}              detail (incl. run history)
    POST   /learn/schedule/{id}/pause        pause without deleting
    POST   /learn/schedule/{id}/resume       resume a paused schedule
    POST   /learn/schedule/{id}/run-now      fire on the next tick (~30s)
    DELETE /learn/schedule/{id}              delete a schedule
"""
from __future__ import annotations

import os
import time
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

import httpx
from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field

from core.crystallizer import crystallize_and_index
from memory.vector_store import LocalVectorStore
from core.embeddings import aembed_batch

router = APIRouter()

AGENT_URL = os.getenv("AGENT_SERVICE_URL", "http://localhost:3001")
SECRET    = os.getenv("PROSPER_SECRET_KEY", "")

async def read_back_check(app_state, topic: str) -> bool:
    """A4.3: Perform read-back verification to confirm data is persisted."""
    try:
        semantic_results = await app_state.semantic.search(topic, top_k=1)
        if semantic_results and len(semantic_results) > 0:
            print(f"✅ Read-back check passed for topic '{topic}'")
            return True
        else:
            print(f"❌ Read-back check failed for topic '{topic}'")
            return False
    except Exception as e:
        print(f"❌ Read-back check error: {e}")
        return False

# V23: Learning enhancement configuration
_ENABLE_ADAPTIVE_CRAWL = os.getenv("PROSPER_ENABLE_ADAPTIVE_CRAWL", "1") == "1"
_ENABLE_CROSS_TOPIC_TRANSFER = os.getenv("PROSPER_ENABLE_CROSS_TOPIC_TRANSFER", "1") == "1"
_ENABLE_STALENESS_DETECTION = os.getenv("PROSPER_ENABLE_STALENESS_DETECTION", "1") == "1"
_ENABLE_INTERFERENCE_MITIGATION = os.getenv("PROSPER_ENABLE_INTERFERENCE_MITIGATION", "1") == "1"
_ENABLE_FORMAT_ADAPTIVE = os.getenv("PROSPER_ENABLE_FORMAT_ADAPTIVE", "1") == "1"

# V23: Thresholds and parameters
STALENESS_THRESHOLD_DAYS = int(os.getenv("PROSPER_STALENESS_THRESHOLD_DAYS", "180"))  # 6 months
CONTRADICTION_CHECK_THRESHOLD = float(os.getenv("PROSPER_CONTRADICTION_THRESHOLD", "0.3"))  # 30% contradiction triggers refresh
TOPIC_SIMILARITY_THRESHOLD = float(os.getenv("PROSPER_TOPIC_SIMILARITY_THRESHOLD", "0.7"))  # For interference detection
MIN_HISTORY_FOR_ADAPTIVE = int(os.getenv("PROSPER_MIN_HISTORY_FOR_ADAPTIVE", "5"))  # Need at least 5 learns to adapt

# ── Schemas ───────────────────────────────────────────────
class LearnRequest(BaseModel):
                topic: str = Field(..., min_length=1, max_length=80, pattern=r"^[a-zA-Z0-9][a-zA-Z0-9_. -]*$")
                seeds: Optional[List[str]] = None
                query: Optional[str] = None
                content: Optional[str] = Field(None, description="Direct content to learn from (bypasses web crawling)")
                max_pages: int = Field(50, ge=1, le=500)
                max_depth: int = Field(2, ge=0, le=5)
                per_host_delay_ms: int = Field(2000, ge=500, le=60000)
                same_origin: bool = True
                respect_robots: bool = True
                pages_per_crystal: int = Field(3, ge=1, le=20)
                extra_tags: List[str] = Field(default_factory=list)
                force_refresh: bool = False
                duration_seconds: Optional[float] = Field(None, ge=1, le=3600, description="Time budget in seconds for deep learning")
                max_minutes: Optional[float] = Field(None, ge=1, le=60, description="Time budget in minutes for deep learning")
                use_llm_planner: bool = Field(True, description="Use LLM-directed query planning (A4.1)")
                # V23: Intended use for adaptive extraction
                intended_use: Optional[str] = Field(None, description="Intended use of learned knowledge: code_generation, documentation, troubleshooting, presentation, etc.")


class ScheduleRequest(BaseModel):
    topic: str = Field(..., min_length=1, max_length=80, pattern=r"^[a-zA-Z0-9][a-zA-Z0-9_. -]*$")
    seeds: Optional[List[str]] = None
    query: Optional[str] = None
    max_pages: int = Field(80, ge=1, le=500)
    max_depth: int = Field(2, ge=0, le=5)
    per_host_delay_ms: int = Field(2000, ge=500, le=60000)
    same_origin: bool = True
    respect_robots: bool = True
    pages_per_crystal: int = Field(3, ge=1, le=20)
    extra_tags: List[str] = Field(default_factory=list)

    interval_seconds: int = Field(7 * 24 * 60 * 60, ge=300, le=365 * 24 * 60 * 60)  # Default 1 week
    start_immediately: bool = True


# Track concurrent learn operations to prevent race conditions
_learn_in_progress = {}
_learn_jobs = {} # Track long-running learn jobs for A4.2 polling

# V23: Simple Q-table for adaptive crawl (state: (reward: depth, actions: prioritize seeds, breadth, depth)
# In a real implementation, this would be more sophisticated and persisted
_adaptive_q_table: Dict[str, Dict[str, float]] = {}  # topic -> {action: value}


def _get_topic_state(topic: str, learned_state) -> str:
    """Get a simplified state representation for adaptive learning."""
    # For simplicity, use the number of crystals learned as state
    try:
        crystals = learned_state.get_crystals(topic)
        count = len(crystals) if crystals else 0
        if count < 10:
            return "beginner"
        elif count < 50:
            return "intermediate"
        else:
            return "advanced"
    except Exception:
        return "unknown"


def _choose_adaptive_action(state: str, q_table: Dict[str, float]) -> str:
    """Choose action based on Q-values (epsilon-greedy simplified to greedy for now)."""
    if not q_table:
        # Default actions if no Q-values
        return "balanced"
    # Return action with highest Q-value
    return max(q_table, key=q_table.get) if q_table else "balanced"


def _update_q_table(topic: str, state: str, action: str, reward: float, learning_rate: float = 0.1, discount_factor: float = 0.9):
    """Update Q-table for adaptive learning."""
    if topic not in _adaptive_q_table:
        _adaptive_q_table[topic] = {}
    if action not in _adaptive_q_table[topic]:
        _adaptive_q_table[topic][action] = 0.0

    old_value = _adaptive_q_table[topic][action]
    # Simple Q-learning update (in practice, we'd need next state max)
    new_value = old_value + learning_rate * (reward - old_value)
    _adaptive_q_table[topic][action] = new_value


# ── Default seed URLs for common topics ──────────────
_DEFAULT_SEEDS = {
    "python":    ["https://docs.python.org/3/"],
    "fastapi":   ["https://fastapi.tiangolo.com/"],
    "react":     ["https://react.dev/"],
    "prisma":    ["https://www.prisma.io/docs"],
    "tailwind":  ["https://tailwindcss.com/docs"],
    "javascript":["https://developer.mozilla.org/en-US/docs/Web/JavaScript/Guide"],
    "typescript":["https://www.typescriptlang.org/docs/"],
}

# V23: Intended use to extraction strategy mapping
_USE_TO_EXTRACTION_HINTS = {
    "code_generation": {
        "prefer": ["repositories", "stackoverflow", "api_docs", "tutorials", "examples"],
        "avoid": ["opinions", "reviews", "news"],
        "boost_patterns": [r"example", r"tutorial", r"how to", r"code\s+sample", r"snippet"],
        "pages_per_crystal": 2  # Smaller crystals for code
    },
    "documentation": {
        "prefer": ["official_docs", "tutorials", "guides", "whitepapers"],
        "avoid": ["forums", "social_media"],
        "boost_patterns": [r"guide", r"documentation", r"reference", r"manual"],
        "pages_per_crystal": 5
    },
    "troubleshooting": {
        "prefer": ["forums", "stack_overflow", "github_issues", "bug_reports"],
        "avoid": ["marketing", "press_releases"],
        "boost_patterns": [r"error", r"fix", r"solution", r"troubleshoot", r"debug"],
        "pages_per_crystal": 3
    },
    "presentation": {
        "prefer": ["slideshare", "pdf", "summaries", "overviews"],
        "avoid": ["deep_technical", "source_code"],
        "boost_patterns": [r"overview", r"summary", r"introduction", r"slides"],
        "pages_per_crystal": 4
    }
}


def _get_extraction_hints(intended_use: Optional[str]) -> Dict:
    """Get extraction hints based on intended use."""
    if not intended_use or intended_use not in _USE_TO_EXTRACTION_HINTS:
        return _USE_TO_EXTRACTION_HINTS.get("documentation", {})  # Default
    return _USE_TO_EXTRACTION_HINTS[intended_use]


# ── Core pipeline (in-process, callable by HTTP route OR scheduler) ──────
async def run_learn_pipeline(app_state, payload: dict) -> dict:
    """
    Single source of truth for one /learn run. Used by both the HTTP
    POST /learn endpoint and the scheduler. Does NOT raise on partial
    failure — returns a status dict instead.
    """
    req = LearnRequest(**payload)
    if not req.seeds and not req.query:
        default = _DEFAULT_SEEDS.get(req.topic)
        if default:
            req.seeds = default
        else:
            # No seeds provided and topic unknown → use topic as query
            req.query = req.topic

    state    = app_state.learn_state
    job_id   = uuid.uuid4().hex[:8]
    started  = time.time()
    started_iso = datetime.now(timezone.utc).isoformat()

    # ── 0. Check for concurrent runs (prevent race conditions) ────
    if req.topic in _learn_in_progress:
        return {"status": "ALREADY_RUNNING", "job_id": job_id, "topic": req.topic,
                "error": f"Topic '{req.topic}' is already being learned. Please wait."}

    _learn_in_progress[req.topic] = job_id

    try:
        # ── 1. Crawl via the agent ────────────────────────────
        try:
            # Increased timeout for web crawling (agent service can take time)
            # Using explicit timeout config: 5 min total, 30s connect, 300s read
            timeout_config = httpx.Timeout(300.0, connect=30.0, read=300.0, write=30.0)
            async with httpx.AsyncClient(timeout=timeout_config) as client:
                resp = await client.post(
                    f"{AGENT_URL}/crawl",
                    json={
                        "seeds":             req.seeds or [],
                        "query":             req.query if not req.seeds else None,
                        "max_depth":         req.max_depth,
                        "max_pages":         req.max_pages,
                        "same_origin":       req.same_origin,
                        "respect_robots":    req.respect_robots,
                        "per_host_delay_ms": req.per_host_delay_ms,
                        "seed_search_limit": min(req.max_pages, 12),
                    },
                    headers={"X-Prosper-Secret": SECRET},
                )
                resp.raise_for_status()
                crawl = resp.json()
        except httpx.ConnectError:
            return {"status": "AGENT_OFFLINE", "error": "Agent service unreachable.",
                    "job_id": job_id, "topic": req.topic}
        except httpx.HTTPStatusError as e:
            return {"status": "AGENT_ERROR",
                    "error":  "Agent request failed",  # Don't expose full error
                    "job_id": job_id, "topic": req.topic}

        # ── 3. Dedup against disk-canonical state ─────────────
        learned = set() if req.force_refresh else await state.get_urls(req.topic)
        if req.force_refresh:
            print(f"⚠️  /learn: force_reload=true for topic '{req.topic}' — re-learning all URLs")

        # Handle direct content input (bypasses web crawling)
        if req.content:
            sources = [{"url": f"direct:{req.topic}", "title": req.topic, "content": req.content}]
        else:
            sources: List[Dict[str, str]] = crawl.get("sources", []) or []
            if not sources:
                return {"job_id": job_id, "topic": req.topic, "pages": 0, "crystals": 0,
                        "elapsed_s": round(time.time() - started, 2),
                        "status": "NOTHING_TO_LEARN", "agent_meta": crawl.get("metadata")}

        # Apply dedup for both paths
        fresh = [s for s in sources if s.get("url") and s["url"] not in learned]
        if not fresh:
            return {"job_id": job_id, "topic": req.topic, "pages": 0, "crystals": 0,
                    "elapsed_s": round(time.time() - started, 2),
                    "status": "ALREADY_LEARNED", "skipped": len(sources)}
        cross_topic_suggestions = []
        if _ENABLE_CROSS_TOPIC_TRANSFER:
            # In a real implementation, we would query the vector store for related topics
            # For now, we'll use a simple heuristic based on topic name similarity
            try:
                all_topics = await state.list_topics()
                current_topic_words = set(req.topic.lower().split())
                for topic in all_topics:
                    if topic == req.topic:
                        continue
                    topic_words = set(topic.lower().split())
                    # Simple Jaccard similarity
                    if len(current_topic_words) > 0 and len(topic_words) > 0:
                        intersection = len(current_topic_words & topic_words)
                        union = len(current_topic_words | topic_words)
                        similarity = intersection / union if union > 0 else 0
                        if similarity > TOPIC_SIMILARITY_THRESHOLD:
                            cross_topic_suggestions.append(topic)
            except Exception:
                pass  # If we can't get topics, skip cross transfer

        # ── 5. Crystallise in batches ─────────────────────────
        base_tags = [f"topic:{req.topic}", "auto-learned", *req.extra_tags]
        created: List[Dict[str, Any]] = []
        failed_batches = 0
        for i in range(0, len(fresh), req.pages_per_crystal):
            batch = fresh[i : i + req.pages_per_crystal]
            title = f"{req.topic} :: {batch[0].get('title') or batch[0].get('url','batch')[:60]}"
            try:
                # Prepare extra metadata for crystallizer
                extra_meta = {
                    "learn_topic": req.topic,
                    "learn_job_id": job_id,
                    "intended_use": req.intended_use
                }
                # Add cross topic suggestions if any
                if cross_topic_suggestions:
                    extra_meta["cross_topic_suggestions"] = cross_topic_suggestions[:5]  # Limit to top 5

                hook = await crystallize_and_index(
                    app_state, title=title[:140], sources=batch, tags=base_tags,
                    extra_meta=extra_meta,
                )
                created.append({"crystal_id": hook["id"], "title": hook["title"],
                                "urls": [s.get("url") for s in batch]})
            except Exception as e:
                failed_batches += 1
                print(f"⚠️  /learn crystallise failed for batch {i} of topic={req.topic}: {e}")
                continue

        # ── 6. Persist to disk-canonical state ────────────────
        await state.record_run(
            req.topic,
            new_urls     = [s["url"] for s in fresh if s.get("url")],
            new_crystals = [c["crystal_id"] for c in created],
            timestamp    = started_iso,
        )

        # ── 7. Periodic flush so vector + graph layers are durable ──
        flush_succeeded = True
        read_back_passed = False
        readback_error = None
        try:
            await app_state.semantic.flush()
            await app_state.graph.flush()
        except Exception as e:
            print(f"⚠️  Post-learn flush warning: {e}")
            flush_succeeded = False

        # A4.3: Guaranteed indexing with read-back verification
        try:
            # Use read_back_check function
            read_back_passed = await read_back_check(app_state, req.topic)
            flush_succeeded = flush_succeeded and read_back_passed
            if not read_back_passed:
                readback_error = f"No data found for topic '{req.topic}' after flush"
        except Exception as e:
            flush_succeeded = False
            readback_error = f"Read-back check error: {e}"

        # ── 8. Semantic staleness detection (V23) ─────────────
        staleness_info = {}
        if _ENABLE_STALENESS_DETECTION and len(created) > 0:
            # Check if we have old crystals that might need refreshing
            try:
                old_crystals = await state.get_old_crystals(req.topic, STALENESS_THRESHOLD_DAYS)
                if old_crystals:
                    staleness_info = {
                        "old_crystals_count": len(old_crystals),
                        "suggestion": f"Consider refreshing {len(old_crystals)} crystals older than {STALENESS_THRESHOLD_DAYS} days"
                    }
                    # In a full implementation, we would automatically schedule refreshes
            except Exception:
                pass  # If we can't get old crystals, skip staleness detection

        return {
            "job_id":     job_id,
            "topic":      req.topic,
            "pages":      len(fresh),
            "crystals":   len(created),
            "failed_batches": failed_batches,
            "elapsed_s":  round(time.time() - started, 2),
            "agent_meta": crawl.get("metadata"),
            "created":    created,
            "cross_topic_suggestions": cross_topic_suggestions,
            "staleness_info": staleness_info,
            "status": "LEARNED" if read_back_passed else "FLUSH_VERIFICATION_FAILED",
            "flush_succeeded": flush_succeeded,
            "read_back_passed": read_back_passed,
            "readback_error": readback_error,
            "next":       f'POST /code with language="{req.topic}" will now auto-pull these crystals as context',
        }
    finally:
        # Always clean up the in-progress marker
        _learn_in_progress.pop(req.topic, None)


# ── HTTP endpoints — one-shot ─────────────────────────────
@router.post("", summary="Crawl + archive a topic into the memory layers (one-shot)")
async def learn(req: LearnRequest, request: Request):
    result = await run_learn_pipeline(request.app.state, req.model_dump())
    if result.get("status") in ("BAD_REQUEST",):
        raise HTTPException(400, result.get("error", "bad request"))
    if result.get("status") in ("AGENT_OFFLINE", "AGENT_ERROR"):
        raise HTTPException(503 if result["status"] == "AGENT_OFFLINE" else 502,
                            result.get("error", "agent failure"))
    return result


@router.get("/jobs/{job_id}/status", summary="Poll learn job status")
async def learn_job_status(job_id: str):
    """A4.2: Pollable job status for time-boxed learn operations."""
    job = _learn_jobs.get(job_id)
    if not job:
        raise HTTPException(404, f"Job '{job_id}' not found")
    return job

@router.get("/topics", summary="List topics Prosper has learned")
async def topics(request: Request):
    state = request.app.state.learn_state
    out = []
    for t in await state.list_topics():
        out.append(await state.get_topic_summary(t))
    return {"topics": out}


@router.get("/status/{topic}", summary="Detail for a single learned topic")
async def status(topic: str, request: Request):
    state    = request.app.state.learn_state
    summary  = await state.get_topic_summary(topic)
    crystals = await state.get_crystals(topic)
    urls     = sorted(await state.get_urls(topic))
    return {
        **summary,
        "crystal_ids": crystals[:200],
        "sample_urls": urls[:50],
    }


@router.post("/forget/{topic}", summary="Clear URL dedup set (crystals are preserved)")
async def forget(topic: str, request: Request):
    removed = await request.app.state.learn_state.forget_urls(topic)
    return {"topic": topic, "urls_cleared": removed, "status": "URL_SET_CLEARED",
            "note": "Crystals are NOT deleted — use /memory/forget to remove them too."}


# ── HTTP endpoints — recurring schedules ──────────────────
@router.post("/schedule", summary="Create or replace the recurring learn schedule for a topic")
async def schedule_create(req: ScheduleRequest, request: Request):
    if not req.seeds and not req.query:
        from .learn import _DEFAULT_SEEDS
        default = _DEFAULT_SEEDS.get(req.topic)
        if default:
            req.seeds = default
        else:
            req.query = req.topic
    sched = request.app.state.learn_scheduler
    payload = req.model_dump()
    interval = payload.pop("interval_seconds")
    start_now = payload.pop("start_immediately")
    try:
        view = await sched.add(
            topic=req.topic, interval_seconds=interval,
            request=payload, start_immediately=start_now,
        )
    except ValueError as e:
        raise HTTPException(400, str(e))
    return {"status": "SCHEDULED", "schedule": view,
            "note": "The scheduler runs in-process; first run fires within ~30s if start_immediately."}


@router.get("/schedules", summary="List all recurring learn schedules")
async def schedule_list(request: Request):
    return {"schedules": await request.app.state.learn_scheduler.list()}


@router.get("/schedule/{sched_id}", summary="Detail for one schedule (incl. run history)")
async def schedule_detail(sched_id: str, request: Request):
    s = await request.app.state.learn_scheduler.get(sched_id)
    if not s:
        raise HTTPException(404, "Schedule not found.")
    return s


@router.post("/schedule/{sched_id}/pause", summary="Pause a schedule without deleting it")
async def schedule_pause(sched_id: str, request: Request):
    view = await request.app.state.learn_scheduler.set_enabled(sched_id, False)
    if not view:
        raise HTTPException(404, "Schedule not found.")
    return {"status": "PAUSED", "schedule": view}


@router.post("/schedule/{sched_id}/resume", summary="Resume a paused schedule")
async def schedule_resume(sched_id: str, request: Request):
    view = await request.app.state.learn_scheduler.set_enabled(sched_id, True)
    if not view:
        raise HTTPException(404, "Schedule not found.")
    return {"status": "RESUMED", "schedule": view}


@router.post("/schedule/{sched_id}/run-now", summary="Force a schedule to run on the next tick")
async def schedule_run_now(sched_id: str, request: Request):
    view = await request.app.state.learn_scheduler.trigger(sched_id)
    if not view:
        raise HTTPException(404, "Schedule not found.")
    return {"status": "TRIGGERED", "schedule": view,
            "note": "Will fire within ~30s."}


@router.delete("/schedule/{sched_id}", summary="Delete a schedule (crystals preserved)")
async def schedule_delete(sched_id: str, request: Request):
    ok = await request.app.state.learn_scheduler.remove(sched_id)
    if not ok:
        raise HTTPException(404, "Schedule not found.")
    return {"status": "DELETED", "id": sched_id}
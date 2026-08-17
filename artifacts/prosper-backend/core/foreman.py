"""
Foreman V28
===========
V28 additions:
  - deadlock_detector: registers/releases missions in the wait-for graph
  - fault_isolator: worker output goes through staging before merge
  - mission_rollback: snapshot before job starts, rollback on failure if auto_rollback=True
  - FaultIsolator staging-aware merge replaces direct merger.merge()
  - emit events through event_bus
"""
from __future__ import annotations

import asyncio
import json
import os
import re
import uuid
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Set

from core import budget, merger
from core.idempotency import cache as idem_cache
from core.llm import llm_call
from core.project_memory import ProjectMemory
from core.workers import POLL_INTERVAL, WorkerPool

# ── V28 imports ────────────────────────────────────────────────────
from core import deadlock_detector, fault_isolator, mission_rollback
from core.event_bus import publish_sync


MAX_SERVICES        = int(os.getenv("PROSPER_FOREMAN_MAX_SERVICES", "8"))
WORKER_CLAIM_TIMEOUT  = float(os.getenv("PROSPER_FOREMAN_CLAIM_TIMEOUT", "600"))
SERVICE_BUILD_TIMEOUT = float(os.getenv("PROSPER_FOREMAN_SERVICE_TIMEOUT", "1800"))
MAX_CONCURRENT_JOBS  = int(os.getenv("PROSPER_FOREMAN_MAX_CONCURRENT", "1"))
RETAIN_JOBS          = int(os.getenv("PROSPER_FOREMAN_RETAIN_JOBS", "50"))
AUTO_ROLLBACK        = os.getenv("PROSPER_FOREMAN_AUTO_ROLLBACK", "false").lower() == "true"


def _utcnow_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


@dataclass
class ServiceTask:
    name: str
    goal: str
    stack: str
    exposes_port: Optional[int] = None
    env_vars: List[str] = field(default_factory=list)
    depends_on: List[str] = field(default_factory=list)
    summary: str = ""
    worker_name: Optional[str]       = None
    worker_job_id: Optional[str]     = None
    worker_project_id: Optional[str] = None
    status: str = "pending"
    error: str  = ""

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


JOB_STATUSES = (
    "pending", "planning", "awaiting_approval", "running",
    "merging", "success", "failed", "cancelled",
)


@dataclass
class ForemanJob:
    id: str
    goal: str
    project_name: str
    status: str = "pending"
    started_at: str = field(default_factory=_utcnow_iso)
    ended_at: Optional[str] = None
    plan: Dict[str, Any] = field(default_factory=dict)
    services: List[ServiceTask] = field(default_factory=list)
    merged_project_id: Optional[str] = None
    summary: str = ""
    require_approval: bool = False
    budget: Dict[str, Any] = field(default_factory=dict)
    incoming_depth: int = 0
    snapshot_id: Optional[str] = None   # V28: rollback snapshot

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class ForemanMetrics:
    jobs_started: int     = 0
    jobs_succeeded: int   = 0
    jobs_failed: int      = 0
    jobs_cancelled: int   = 0
    jobs_rolled_back: int = 0
    services_built: int   = 0
    services_failed: int  = 0
    rejected_concurrent: int = 0

    def snapshot(self) -> Dict[str, int]:
        return asdict(self)


_MEGA_ARCHITECT_SYSTEM = """You are Prosper's Mega-Architect.
You decompose a SaaS goal into a small graph of independently buildable services.
Return STRICT JSON ONLY. No prose, no markdown fences."""

_MEGA_ARCHITECT_USER_TEMPLATE = """SaaS goal:
{goal}

Constraints:
- 2 to 6 services. Fewer is better.
- Each service must be a SEPARATE process with a clear API boundary.
- Pick from: python+fastapi | node+express | html+js | python+cli.
- Every backend service must expose a port (3000-9999).
- The `depends_on` list must be acyclic.
- Emit a top-level `contracts` field.

Return JSON shaped exactly like:
{{
  "name": "<kebab-case project name>",
  "summary": "<one sentence>",
  "shared_env": {{}},
  "contracts": {{}},
  "services": [
    {{
      "name": "<kebab-case>",
      "stack": "python+fastapi",
      "summary": "<one line>",
      "goal": "<self-contained build instructions>",
      "exposes_port": 8001,
      "env_vars": [],
      "depends_on": []
    }}
  ]
}}"""


class Foreman:
    def __init__(self, pool: WorkerPool, projects: ProjectMemory):
        self.pool     = pool
        self.projects = projects
        self._jobs: Dict[str, ForemanJob]       = {}
        self._tasks: Dict[str, asyncio.Task]    = {}
        self._approval_events: Dict[str, asyncio.Event] = {}
        self.metrics = ForemanMetrics()

    def start(
        self,
        goal: str,
        project_name: str,
        *,
        run_install: bool = False,
        run_smoke: bool = False,
        max_iterations: Optional[int] = None,
        require_approval: bool = False,
        allow_exec: Optional[bool] = None,
        idempotency_key: Optional[str] = None,
        incoming_depth: int = 0,
    ) -> ForemanJob:
        if idempotency_key:
            cached = idem_cache().get("foreman", idempotency_key)
            if cached and cached in self._jobs:
                return self._jobs[cached]

        active = sum(
            1 for j in self._jobs.values()
            if j.status in ("pending", "planning", "awaiting_approval", "running", "merging")
        )
        if active >= MAX_CONCURRENT_JOBS:
            self.metrics.rejected_concurrent += 1
            raise RuntimeError(f"Too many active foreman jobs ({active}/{MAX_CONCURRENT_JOBS}).")

        job = ForemanJob(
            id=str(uuid.uuid4()),
            goal=goal,
            project_name=project_name,
            require_approval=require_approval,
            incoming_depth=incoming_depth,
        )
        self._jobs[job.id] = job
        self._gc_jobs()
        self.metrics.jobs_started += 1
        if idempotency_key:
            idem_cache().put("foreman", idempotency_key, job.id)
        if require_approval:
            self._approval_events[job.id] = asyncio.Event()

        self._tasks[job.id] = asyncio.create_task(
            self._run(job, run_install=run_install, run_smoke=run_smoke,
                      max_iterations=max_iterations, allow_exec=allow_exec)
        )
        publish_sync("mission.started", job_id=job.id, goal=goal[:80])
        return job

    def get(self, job_id: str) -> Optional[ForemanJob]:
        return self._jobs.get(job_id)

    def list(self) -> List[ForemanJob]:
        return list(self._jobs.values())

    def approve(self, job_id: str) -> bool:
        event = self._approval_events.get(job_id)
        if not event:
            return False
        event.set()
        return True

    async def cancel(self, job_id: str) -> bool:
        task = self._tasks.get(job_id)
        if not task or task.done():
            return False
        task.cancel()
        job = self._jobs[job_id]
        job.status  = "cancelled"
        job.ended_at = _utcnow_iso()
        self.metrics.jobs_cancelled += 1
        deadlock_detector.release(job_id)
        publish_sync("mission.cancelled", job_id=job_id)
        return True

    async def rollback(self, job_id: str) -> dict:
        job = self._jobs.get(job_id)
        if not job or not job.snapshot_id:
            return {"error": "No snapshot available for this job"}
        result = mission_rollback.rollback(job.snapshot_id)
        self.metrics.jobs_rolled_back += 1
        publish_sync("mission.rollback", job_id=job_id, **result)
        return result

    def _gc_jobs(self) -> None:
        if len(self._jobs) <= RETAIN_JOBS:
            return
        terminal  = ("success", "failed", "cancelled")
        completed = [(jid, j) for jid, j in self._jobs.items()
                     if j.status in terminal and j.ended_at]
        completed.sort(key=lambda kv: kv[1].ended_at or "")
        for jid, _ in completed:
            if len(self._jobs) <= RETAIN_JOBS:
                break
            self._jobs.pop(jid, None)
            self._tasks.pop(jid, None)
            self._approval_events.pop(jid, None)

    async def _run(self, job: ForemanJob, *, run_install, run_smoke,
                   max_iterations, allow_exec) -> None:
        try:
            # ── V28: Snapshot workspace before starting ────
            try:
                job.snapshot_id = mission_rollback.take_snapshot(job.id)
            except Exception as e:
                print(f"[Foreman] Snapshot failed for {job.id}: {e}")

            # 1. Plan
            job.status = "planning"
            plan       = await self._plan(job)
            job.plan   = plan

            services = _services_from_plan(plan)
            services = _dedupe_services(services)
            if not services:
                job.status  = "failed"
                job.summary = "Mega-architect returned no usable services."
                self.metrics.jobs_failed += 1
                return
            cycle = _detect_cycle(services)
            if cycle:
                job.status  = "failed"
                job.summary = f"depends_on graph has a cycle: {' -> '.join(cycle)}"
                self.metrics.jobs_failed += 1
                return

            job.services = services

            # 2. Optional human gate
            if job.require_approval:
                job.status = "awaiting_approval"
                event = self._approval_events.get(job.id)
                if event is None:
                    job.status  = "failed"
                    job.summary = "Approval event not initialized."
                    self.metrics.jobs_failed += 1
                    return
                await asyncio.wait_for(event.wait(), timeout=WORKER_CLAIM_TIMEOUT)

            # 3. Build in topological waves
            job.status = "running"
            service_map = {svc.name: svc for svc in job.services}
            waves       = _topological_waves(job.services)

            for wave_idx, wave in enumerate(waves):
                wave_tasks = [
                    self._build_service(job, svc, service_map, plan,
                                         run_install=run_install, run_smoke=run_smoke,
                                         max_iterations=max_iterations, allow_exec=allow_exec)
                    for svc in wave
                ]
                await asyncio.gather(*wave_tasks)

            failed_services = [s for s in job.services if s.status == "failed"]
            if failed_services:
                job.status  = "failed"
                job.summary = f"{len(failed_services)} service(s) failed."
                job.ended_at = _utcnow_iso()
                self.metrics.jobs_failed += 1
                publish_sync("mission.failed", job_id=job.id, failures=len(failed_services))
                # V28: auto rollback
                if AUTO_ROLLBACK and job.snapshot_id:
                    await self.rollback(job.id)
                return

            # 4. V28: Fault-isolator merge (staging → project)
            job.status = "merging"
            target_dir = Path(os.getenv("PROSPER_PROJECT_DIR", "/workspace")) / job.project_name
            target_dir.mkdir(parents=True, exist_ok=True)
            merge_stats = fault_isolator.merge_successful_stages(job.id, target_dir)
            print(f"[Foreman] Staged merge: {merge_stats}")

            # Phase 0 fix (C.3/C.9): check merge_stats and fail if nothing merged
            if merge_stats["merged"] == 0:
                raise RuntimeError(
                    f"Merge failed: no successful stages to merge "
                    f"(skipped={merge_stats['skipped']})"
                )
            if merge_stats["skipped"] > 0:
                print(f"[Foreman] Warning: {merge_stats['skipped']} stage(s) skipped due to failure")

            # Also run original merger for docker-compose etc
            try:
                project_results = [
                    {"name": svc.name, "project_id": svc.worker_project_id, "stack": svc.stack}
                    for svc in job.services if svc.status == "success"
                ]
                merged = await merger.merge(
                    job_id=job.id,
                    project_name=job.project_name,
                    services=project_results,
                    projects=self.projects,
                    shared_env=plan.get("shared_env", {}),
                    contracts=plan.get("contracts", {}),
                )
                job.merged_project_id = merged.get("project_id")
            except Exception as e:
                print(f"[Foreman] Merger warning (staging already done): {e}")

            job.status  = "success"
            job.summary = f"Built {len(job.services)} service(s) successfully."
            job.ended_at = _utcnow_iso()
            job.budget   = budget.snapshot(job.id)
            self.metrics.jobs_succeeded += 1
            self.metrics.services_built += len(job.services)
            fault_isolator.cleanup_job_staging(job.id)
            deadlock_detector.release(job.id)
            publish_sync("mission.completed", job_id=job.id, services=len(job.services))

        except asyncio.CancelledError:
            job.status   = "cancelled"
            job.ended_at = _utcnow_iso()
            deadlock_detector.release(job.id)
            raise
        except Exception as e:
            job.status   = "failed"
            job.summary  = str(e)[:500]
            job.ended_at = _utcnow_iso()
            self.metrics.jobs_failed += 1
            deadlock_detector.release(job.id)
            publish_sync("mission.failed", job_id=job.id, error=str(e)[:200])
            if AUTO_ROLLBACK and job.snapshot_id:
                await self.rollback(job.id)

    async def _plan(self, job: ForemanJob) -> Dict[str, Any]:
        prompt = _MEGA_ARCHITECT_USER_TEMPLATE.format(goal=job.goal)
        raw = await llm_call(prompt, system=_MEGA_ARCHITECT_SYSTEM, mode="plan",
                              json_mode=True, job_id=job.id)
        clean = raw.strip()
        if clean.startswith("```"):
            clean = re.sub(r"^```[^\n]*\n?", "", clean)
            clean = re.sub(r"\n?```$", "", clean.rstrip())
        return json.loads(clean)

    async def _build_service(
        self,
        job: ForemanJob,
        svc: ServiceTask,
        service_map: Dict[str, ServiceTask],
        plan: Dict[str, Any],
        *,
        run_install: bool,
        run_smoke: bool,
        max_iterations: Optional[int],
        allow_exec: Optional[bool],
    ) -> None:
        # V28: register in deadlock detector
        resource_id = f"worker:{svc.name}"
        deadlock_detector.register_wait(job.id, resource_id, priority=2)

        worker = None
        try:
            worker = await asyncio.wait_for(
                self.pool.claim(depth=job.incoming_depth),
                timeout=WORKER_CLAIM_TIMEOUT,
            )
        except (asyncio.TimeoutError, RuntimeError) as e:
            svc.status = "failed"
            svc.error  = f"Worker claim failed: {e}"
            self.metrics.services_failed += 1
            deadlock_detector.release(job.id)
            return

        deadlock_detector.register_hold(resource_id, job.id)
        svc.worker_name = worker.name
        svc.status      = "running"

        # Dependency summaries
        dep_summaries = {
            d: service_map[d].summary
            for d in svc.depends_on
            if d in service_map and service_map[d].summary
        }

        try:
            async with fault_isolator.WorkerStage(job.id, svc.name) as stage:
                result = await asyncio.wait_for(
                    worker.build(
                        goal=svc.goal,
                        stack=svc.stack,
                        exposes_port=svc.exposes_port,
                        run_install=run_install,
                        run_smoke=run_smoke,
                        max_iterations=max_iterations,
                        allow_exec=allow_exec,
                        contracts=plan.get("contracts", {}),
                        depends_on_summaries=dep_summaries,
                        shared_env=plan.get("shared_env", {}),
                    ),
                    timeout=SERVICE_BUILD_TIMEOUT,
                )
                svc.worker_project_id = result.get("project_id")
                svc.summary           = result.get("summary", "")
                svc.status            = "success"
                self.metrics.services_built += 1
        except Exception as e:
            svc.status = "failed"
            svc.error  = str(e)[:300]
            self.metrics.services_failed += 1
        finally:
            self.pool.release(worker)
            deadlock_detector.release(job.id)


# ── Helpers ────────────────────────────────────────────────────────

def _services_from_plan(plan: Dict) -> List[ServiceTask]:
    raw = plan.get("services", [])
    if not isinstance(raw, list):
        return []
    tasks = []
    for svc in raw[:MAX_SERVICES]:
        if not isinstance(svc, dict) or not svc.get("name"):
            continue
        tasks.append(ServiceTask(
            name=svc["name"],
            goal=svc.get("goal", ""),
            stack=svc.get("stack", "python+fastapi"),
            exposes_port=svc.get("exposes_port"),
            env_vars=svc.get("env_vars", []),
            depends_on=svc.get("depends_on", []),
            summary=svc.get("summary", ""),
        ))
    return tasks


def _dedupe_services(services: List[ServiceTask]) -> List[ServiceTask]:
    seen: Set[str] = set()
    out: List[ServiceTask] = []
    for svc in services:
        if svc.name not in seen:
            seen.add(svc.name)
            out.append(svc)
    return out


def _detect_cycle(services: List[ServiceTask]) -> List[str]:
    graph: Dict[str, List[str]] = {svc.name: svc.depends_on for svc in services}
    visited: Set[str] = set()
    stack:   Set[str] = set()

    def dfs(node: str, path: List[str]) -> List[str]:
        visited.add(node)
        stack.add(node)
        path.append(node)
        for neighbor in graph.get(node, []):
            if neighbor not in visited:
                result = dfs(neighbor, path)
                if result:
                    return result
            elif neighbor in stack:
                idx = path.index(neighbor)
                return path[idx:]
        stack.discard(node)
        path.pop()
        return []

    for node in list(graph.keys()):
        if node not in visited:
            result = dfs(node, [])
            if result:
                return result
    return []


def _topological_waves(services: List[ServiceTask]) -> List[List[ServiceTask]]:
    remaining = list(services)
    built:  Set[str] = set()
    waves: List[List[ServiceTask]] = []
    while remaining:
        wave = [s for s in remaining if all(d in built for d in s.depends_on)]
        if not wave:
            wave = remaining[:]   # break potential stall
        waves.append(wave)
        for s in wave:
            built.add(s.name)
        remaining = [s for s in remaining if s not in wave]
    return waves

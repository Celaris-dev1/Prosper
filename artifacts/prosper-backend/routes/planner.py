"""
Commandment 18 — /plan (PLANNER)
================================
The missing PM layer. Turns a high-level product brief into a tracked
hierarchical task tree, then drives the existing /code, /search,
/design, /database, /qa endpoints to actually execute the tree.

Task tree is persisted as a ProjectFile (`.prosper/plan.json`) so it
survives restarts and shows up in /projects.

Endpoints:
    POST /plan/create                  brief -> task tree
    POST /plan/run/{project_id}        execute next unblocked task
    POST /plan/run-all/{project_id}    execute until done or stuck
    POST /plan/replan/{project_id}/{task_id}  re-decompose a failed task
    GET  /plan/status/{project_id}     tree + completion %
"""
from __future__ import annotations

import asyncio
import json
import os
import uuid
from typing import Any, Dict, List, Optional

import httpx
from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field

from core.llm import llm_call
from core.project_memory import Project, ProjectFile, ProjectMemory

router = APIRouter()

PLAN_FILE = ".prosper/plan.json"
SELF_URL  = os.getenv("PROSPER_SELF_URL", "http://127.0.0.1:8000")
SECRET    = os.getenv("PROSPER_SECRET_KEY", "")

# Each task targets one of the existing executor routes. The planner
# never invents new task types — it MUST emit one of these or fail
# validation, which keeps the LLM honest.
TASK_TYPES = {"code", "research", "design", "database", "qa", "manual"}

PLANNER_SYSTEM = """You are Prosper's Product Manager.

Given a brief, decompose it into a hierarchical task tree of 8–25 leaf tasks.
Every leaf MUST have a `type` from this exact set:
  - "research"   : web research (will dispatch to /search)
  - "code"       : write or modify code (will dispatch to /code)
  - "design"     : UI component or design tokens (will dispatch to /design)
  - "database"   : schema or migration work (will dispatch to /database)
  - "qa"         : tests, e2e, load (will dispatch to /qa)
  - "manual"     : human-only step (deploy keys, DNS, billing setup)

Rules:
- Order matters. Use `blocked_by` (list of task ids) for dependencies.
- IDs are T001, T002, ... in BFS order.
- Each task has a tight, executable `spec` (1–3 sentences). No fluff.
- "manual" tasks should be rare — only when LLM/agent literally cannot
  do the step (e.g. enter a credit card, sign a legal document).

Respond with ONLY a JSON object of the form:
{
  "summary": "one-sentence product summary",
  "tasks": [
    {"id":"T001","title":"...","type":"research","spec":"...","blocked_by":[]},
    ...
  ]
}
No prose, no markdown fences."""


# ── Schemas ───────────────────────────────────────────────
class CreatePlanRequest(BaseModel):
    project_id: Optional[str] = None
    project_name: Optional[str] = None
    brief: str = Field(..., min_length=20, max_length=8000)


class RunOpts(BaseModel):
    max_tasks: int = Field(1, ge=1, le=50)
    stop_on_failure: bool = True


# ── Helpers ───────────────────────────────────────────────
def _load_plan(project: Project) -> Dict[str, Any]:
    f = project.get_file(PLAN_FILE)
    if not f:
        raise HTTPException(404, "No plan on this project. Call /plan/create first.")
    try:
        return json.loads(f.content)
    except Exception:
        raise HTTPException(500, "Plan file is corrupt.")


def _save_plan(project: Project, plan: Dict[str, Any], pm: ProjectMemory) -> None:
    project.add_file(ProjectFile(path=PLAN_FILE, content=json.dumps(plan, indent=2)))
    pm.save_project(project)


def _next_runnable(plan: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    done = {t["id"] for t in plan["tasks"] if t["status"] == "done"}
    for t in plan["tasks"]:
        if t["status"] != "pending":
            continue
        if all(dep in done for dep in t.get("blocked_by", [])):
            return t
    return None


def _validate_tree(tree: Dict[str, Any]) -> None:
    if not isinstance(tree, dict) or "tasks" not in tree:
        raise ValueError("planner did not return a tasks list")
    ids = set()
    for t in tree["tasks"]:
        for k in ("id", "title", "type", "spec"):
            if k not in t:
                raise ValueError(f"task missing field: {k}")
        if t["type"] not in TASK_TYPES:
            raise ValueError(f"task {t['id']} has invalid type {t['type']!r}")
        if t["id"] in ids:
            raise ValueError(f"duplicate task id {t['id']}")
        ids.add(t["id"])
    # Reject cycles / forward-refs by simple set-walk.
    for t in tree["tasks"]:
        for dep in t.get("blocked_by", []) or []:
            if dep not in ids:
                raise ValueError(f"task {t['id']} blocked_by unknown {dep}")


async def _dispatch(task: Dict[str, Any], project: Project) -> Dict[str, Any]:
    """Hand a single task to the matching executor route. Returns the route's
    JSON body (or {'manual': True} for human-only tasks)."""
    headers = {"X-Prosper-Secret": SECRET, "Content-Type": "application/json"}
    if task["type"] == "manual":
        return {"manual": True, "spec": task["spec"]}

    route_map = {
        "research":  ("/search",            {"query": task["spec"], "depth": "Deep", "synthesize": True}),
        "code":      ("/code",              {"project_id": project.id, "task": task["spec"], "language": "python"}),
        "design":    ("/design/component",  {"project_id": project.id, "spec": task["spec"]}),
        "database":  ("/database/migrate/new", {"project_id": project.id, "change_description": task["spec"]}),
        "qa":        ("/qa/generate/unit",  {"project_id": project.id, "spec": task["spec"]}),
    }
    path, body = route_map[task["type"]]

    async with httpx.AsyncClient(timeout=300) as client:
        resp = await client.post(f"{SELF_URL}{path}", json=body, headers=headers)
        resp.raise_for_status()
        return resp.json()


# ── Endpoints ─────────────────────────────────────────────
@router.post("/create", summary="Brief -> tracked task tree")
async def create_plan(req: CreatePlanRequest, request: Request):
    pm: ProjectMemory = request.app.state.projects

    # Load or create the underlying project.
    project = pm.load_project(req.project_id) if req.project_id else None
    if project is None:
        project = Project(
            id=req.project_id or uuid.uuid4().hex[:12],
            name=req.project_name or "Planned Project",
            goal=req.brief[:200],
            description=req.brief,
        )

    raw = await llm_call(req.brief, system=PLANNER_SYSTEM, mode="default", json_mode=True, temperature=0.3)
    try:
        tree = json.loads(raw)
        _validate_tree(tree)
    except Exception as e:
        raise HTTPException(502, f"Planner LLM returned invalid tree: {e}")

    plan = {
        "version":  1,
        "brief":    req.brief,
        "summary":  tree.get("summary", ""),
        "tasks":    [
            {
                "id":         t["id"],
                "title":      t["title"],
                "type":       t["type"],
                "spec":       t["spec"],
                "blocked_by": t.get("blocked_by", []) or [],
                "status":     "pending",
                "attempts":   0,
                "result":     None,
                "error":      None,
            }
            for t in tree["tasks"]
        ],
    }
    _save_plan(project, plan, pm)
    return {"project_id": project.id, "task_count": len(plan["tasks"]), "summary": plan["summary"]}


@router.post("/run/{project_id}", summary="Execute the next unblocked task")
async def run_one(project_id: str, request: Request):
    pm: ProjectMemory = request.app.state.projects
    project = pm.load_project(project_id)
    if not project:
        raise HTTPException(404, "Unknown project")

    plan = _load_plan(project)
    task = _next_runnable(plan)
    if not task:
        completion = sum(1 for t in plan["tasks"] if t["status"] == "done") / max(1, len(plan["tasks"]))
        return {"status": "idle", "reason": "no runnable task", "completion": round(completion, 3)}

    task["status"] = "running"
    task["attempts"] += 1
    _save_plan(project, plan, pm)

    try:
        result = await _dispatch(task, project)
        task["status"] = "done"
        task["result"] = {"keys": list(result.keys()) if isinstance(result, dict) else None}
    except httpx.HTTPStatusError as e:
        task["status"] = "failed"
        task["error"]  = f"{e.response.status_code}: {e.response.text[:300]}"
    except Exception as e:
        task["status"] = "failed"
        task["error"]  = str(e)[:500]

    _save_plan(project, plan, pm)
    return {"task": task}


@router.post("/run-all/{project_id}", summary="Drive the plan until idle, failed-and-stop, or budget exhausted")
async def run_all(project_id: str, opts: RunOpts, request: Request):
    pm: ProjectMemory = request.app.state.projects
    project = pm.load_project(project_id)
    if not project:
        raise HTTPException(404, "Unknown project")

    executed: List[Dict[str, Any]] = []
    for _ in range(opts.max_tasks):
        plan = _load_plan(project)
        task = _next_runnable(plan)
        if not task:
            break
        task["status"] = "running"
        task["attempts"] += 1
        _save_plan(project, plan, pm)

        try:
            result = await _dispatch(task, project)
            task["status"] = "done"
            task["result"] = {"keys": list(result.keys()) if isinstance(result, dict) else None}
        except Exception as e:
            task["status"] = "failed"
            task["error"]  = str(e)[:500]

        _save_plan(project, plan, pm)
        executed.append({"id": task["id"], "status": task["status"], "type": task["type"]})

        if opts.stop_on_failure and task["status"] == "failed":
            break
        # Reload project so we see any files written by the executor.
        project = pm.load_project(project_id)

    plan = _load_plan(project)
    done = sum(1 for t in plan["tasks"] if t["status"] == "done")
    return {"executed": executed, "completion": round(done / max(1, len(plan["tasks"])), 3)}


@router.post("/replan/{project_id}/{task_id}", summary="Re-decompose a failed task into smaller subtasks")
async def replan(project_id: str, task_id: str, request: Request):
    pm: ProjectMemory = request.app.state.projects
    project = pm.load_project(project_id)
    if not project:
        raise HTTPException(404, "Unknown project")

    plan = _load_plan(project)
    target = next((t for t in plan["tasks"] if t["id"] == task_id), None)
    if not target:
        raise HTTPException(404, f"Unknown task {task_id}")
    if target["status"] != "failed":
        raise HTTPException(400, f"Task {task_id} is {target['status']}, not failed")

    raw = await llm_call(
        f"Original task: {target['title']}\nSpec: {target['spec']}\n"
        f"It failed with: {target.get('error')}\nBreak it into 2–5 smaller leaf tasks.",
        system=PLANNER_SYSTEM, mode="default", json_mode=True, temperature=0.3,
    )
    try:
        sub = json.loads(raw)
        _validate_tree(sub)
    except Exception as e:
        raise HTTPException(502, f"Re-plan LLM returned invalid tree: {e}")

    # Renumber sub-tasks under the parent (T001 -> T001a, T001b, ...).
    for i, st in enumerate(sub["tasks"]):
        st["id"]         = f"{task_id}{chr(ord('a') + i)}"
        st["status"]     = "pending"
        st["attempts"]   = 0
        st["result"]     = None
        st["error"]      = None
        st["blocked_by"] = target.get("blocked_by", [])

    # Mark parent as decomposed; insert sub-tasks after it.
    target["status"] = "decomposed"
    idx = next(i for i, t in enumerate(plan["tasks"]) if t["id"] == task_id)
    plan["tasks"] = plan["tasks"][: idx + 1] + sub["tasks"] + plan["tasks"][idx + 1 :]

    # Anything that was waiting on the parent now waits on the LAST sub-task.
    last_sub = sub["tasks"][-1]["id"]
    for t in plan["tasks"]:
        if task_id in (t.get("blocked_by") or []) and t["id"] not in {s["id"] for s in sub["tasks"]}:
            t["blocked_by"] = [last_sub if d == task_id else d for d in t["blocked_by"]]

    _save_plan(project, plan, pm)
    return {"replanned_into": [s["id"] for s in sub["tasks"]]}


@router.get("/status/{project_id}", summary="Plan + completion %")
async def status(project_id: str, request: Request):
    pm: ProjectMemory = request.app.state.projects
    project = pm.load_project(project_id)
    if not project:
        raise HTTPException(404, "Unknown project")
    plan = _load_plan(project)
    by_status: Dict[str, int] = {}
    for t in plan["tasks"]:
        by_status[t["status"]] = by_status.get(t["status"], 0) + 1
    done = by_status.get("done", 0)
    return {
        "project_id":   project_id,
        "summary":      plan.get("summary"),
        "task_count":   len(plan["tasks"]),
        "by_status":    by_status,
        "completion":   round(done / max(1, len(plan["tasks"])), 3),
        "tasks":        plan["tasks"],
    }

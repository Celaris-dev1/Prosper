"""
/build — Iterative Project Builder
...
"""
from __future__ import annotations

import asyncio, base64, io, os, re, uuid, zipfile
from io import BytesIO
from pathlib import Path
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Header, HTTPException, Request
from pydantic import BaseModel, Field

router = APIRouter()

MAX_WORKER_DEPTH = int(os.getenv("PROSPER_WORKER_MAX_DEPTH", "1"))

# ── Schemas ────────────────────────────────────────────────
class BuildRequest(BaseModel):
    goal: str = Field(..., min_length=10, max_length=4000)
    project_name: str = Field(..., min_length=1, max_length=80)
    run_install: bool = Field(True, description="Run pip install / npm install during verification.")
    run_smoke: bool = Field(True, description="Start entrypoint and verify it stays alive.")
    max_iterations: Optional[int] = Field(None, ge=1, le=20)
    allow_exec: Optional[bool] = Field(None)

class BuildStartResponse(BaseModel):
    job_id: str; project_id: str; status: str; started_at: str
    poll_url: str; cancel_url: str

class IterationLogItem(BaseModel):
    iter: int; phase: str; started_at: str; ended_at: str; notes: str
    files_changed: List[str]; verifier_summary: str; verifier_passed: Optional[bool]

class BuildJobResponse(BaseModel):
    id: str; project_id: str; goal: str; status: str; started_at: str
    ended_at: Optional[str]; architecture: dict; iterations: List[IterationLogItem]
    final_summary: str; budget: dict

class BuildJobSummary(BaseModel):
    id: str; project_id: str; status: str; goal: str; started_at: str
    ended_at: Optional[str]; iterations: int

class BuildJobsResponse(BaseModel):
    jobs: List[BuildJobSummary]

class BuildCancelResponse(BaseModel):
    job_id: str; cancelled: bool; status: str

class FileEntry(BaseModel):
    path: str; size: int; hash: str; content: Optional[str]

class BuildFilesResponse(BaseModel):
    project_id: str; name: str; goal: str; file_count: int
    files: List[FileEntry]; build_job: Optional[dict]

# ── Helpers ────────────────────────────────────────────────────
def _absolute_url(request: Request, path: str) -> str:
    base = str(request.base_url).rstrip("/")
    return f"{base}{path}"

def _check_depth(depth_header: Optional[str]) -> None:
    if not depth_header: return
    try:
        depth = int(depth_header.strip())
    except ValueError:
        return
    if depth >= MAX_WORKER_DEPTH:
        raise HTTPException(status_code=409, detail=f"Worker recursion depth {depth} >= cap {MAX_WORKER_DEPTH}; refusing to nest.")

# ── New: auto‑test & delivery helpers ─────────────────────
async def _run_project_test(project_path: str) -> dict:
    try:
        req_file = os.path.join(project_path, "requirements.txt")
        if os.path.exists(req_file):
            proc = await asyncio.create_subprocess_shell(
                f"cd {project_path} && pip install -r requirements.txt -q 2>&1",
                stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.STDOUT,
            )
            stdout, _ = await asyncio.wait_for(proc.communicate(), timeout=60)
        else:
            stdout = b"(no requirements.txt)"
        entry = "main.py"
        proc = await asyncio.create_subprocess_shell(
            f"cd {project_path} && python {entry} 2>&1",
            stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.STDOUT,
        )
        run_stdout, _ = await asyncio.wait_for(proc.communicate(), timeout=15)
        return {
            "status": "completed",
            "install_output": stdout.decode("utf-8", "replace")[-2000:],
            "run_output": run_stdout.decode("utf-8", "replace")[-2000:],
            "exit_code": proc.returncode,
        }
    except asyncio.TimeoutError:
        return {"status": "timeout", "error": "Test timed out after 15 seconds"}
    except Exception as e:
        return {"status": "error", "error": str(e)}

async def _deliver_build(project_id: str, project_name: str, files: list[dict], deep) -> Optional[str]:
    buf = BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        for f in files:
            zf.writestr(f["path"], f["content"])
    buf.seek(0)
    try:
        msg_id, _ = await deep.send_build_zip(
            buf.getvalue(),
            f"prosper-build-{project_id[:8]}.zip",
            f"📦 Build Complete | {project_name}",
        )
        return f"https://t.me/c/{os.getenv('TELEGRAM_CHANNEL_ID','')}/{msg_id}"
    except Exception as e:
        print(f"Telegram delivery failed: {e}")
        return None

async def _push_to_github(project_name: str, files: list[dict], app_state) -> Optional[str]:
    try:
        user = await app_state.working.get("user:github_user") or os.getenv("GITHUB_USER", "")
        token = await app_state.working.get("user:github_token") or os.getenv("GITHUB_TOKEN", "")
        if not user or not token:
            return None
        import httpx
        headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}
        repo_name = project_name.lower().replace(" ", "-").replace("_", "-")[:100]
        async with httpx.AsyncClient(timeout=60) as client:
            resp = await client.post(
                "https://api.github.com/user/repos",
                json={"name": repo_name, "private": True, "auto_init": True},
                headers=headers,
            )
            if resp.status_code == 422:
                repo_name = f"{repo_name}-{uuid.uuid4().hex[:6]}"
                resp = await client.post(
                    "https://api.github.com/user/repos",
                    json={"name": repo_name, "private": True, "auto_init": True},
                    headers=headers,
                )
            if resp.status_code not in (200, 201):
                return None
            for f in files:
                path = f["path"]
                content = f["content"]
                encoded = base64.b64encode(content.encode("utf-8")).decode("utf-8")
                await client.put(
                    f"https://api.github.com/repos/{user}/{repo_name}/contents/{path}",
                    json={"message": f"Add {path}", "content": encoded},
                    headers=headers,
                )
        return f"https://github.com/{user}/{repo_name}"
    except Exception as e:
        print(f"GitHub push failed: {e}")
        return None

# ── Routes (original endpoints follow) ─────────────────────
@router.post("/start", summary="Start a new iterative build", response_model=BuildStartResponse)
async def build_start(
    req: BuildRequest,
    request: Request,
    idempotency_key: Optional[str] = Header(None, alias="Idempotency-Key"),
    x_prosper_worker_depth: Optional[str] = Header(None, alias="X-Prosper-Worker-Depth"),
):
    _check_depth(x_prosper_worker_depth)
    builder = request.app.state.builder
    job = builder.start(
        goal=req.goal,
        project_name=req.project_name,
        run_install=req.run_install,
        run_smoke=req.run_smoke,
        max_iterations=req.max_iterations,
        allow_exec=req.allow_exec,
        idempotency_key=idempotency_key,
    )
    return BuildStartResponse(
        job_id=job.id,
        project_id=job.project_id,
        status=job.status,
        started_at=job.started_at,
        poll_url=_absolute_url(request, f"/build/jobs/{job.id}"),
        cancel_url=_absolute_url(request, f"/build/jobs/{job.id}"),
    )

@router.get("/jobs", summary="List every build job in this process", response_model=BuildJobsResponse)
async def build_list(request: Request):
    builder = request.app.state.builder
    return BuildJobsResponse(
        jobs=[
            BuildJobSummary(
                id=j.id,
                project_id=j.project_id,
                status=j.status,
                goal=j.goal[:200],
                started_at=j.started_at,
                ended_at=j.ended_at,
                iterations=len(j.iterations),
            )
            for j in builder.list()
        ]
    )

@router.get("/jobs/{job_id}", summary="Full job state including every iteration log", response_model=BuildJobResponse)
async def build_get(job_id: str, request: Request):
    builder = request.app.state.builder
    job = builder.get(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    return BuildJobResponse(**job.to_dict())

@router.delete("/jobs/{job_id}", summary="Cancel a running build", response_model=BuildCancelResponse)
async def build_cancel(job_id: str, request: Request):
    builder = request.app.state.builder
    job = builder.get(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    cancelled = await builder.cancel(job_id)
    return BuildCancelResponse(job_id=job_id, cancelled=cancelled, status=job.status)

@router.get("/projects/{project_id}/files", summary="List files produced by a build", response_model=BuildFilesResponse)
async def build_project_files(project_id: str, request: Request, include_content: bool = False):
    project = request.app.state.projects.load_project(project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    files: List[FileEntry] = []
    for path, pf in sorted(project.files.items()):
        entry = FileEntry(
            path=path,
            size=len(pf.content),
            hash=pf.hash,
            content=pf.content if include_content else None,
        )
        files.append(entry)
    return BuildFilesResponse(
        project_id=project_id,
        name=project.name,
        goal=project.goal,
        file_count=len(files),
        files=files,
        build_job=project.context.get("build_job"),
    )

# ── Hook: after builder completes, run auto‑test + deliver to Telegram + GitHub ──
import json as _json
from fastapi.responses import StreamingResponse as _StreamingResponse


@router.get("/jobs/{job_id}/stream")
async def stream_build_job_events(
    job_id: str,
    request: Request,
    x_prosper_secret: str = Header(""),
):
    """SSE stream of build animation events. Clients connect with EventSource or fetch+ReadableStream."""
    SECRET = os.getenv("PROSPER_SECRET_KEY", "")
    if SECRET and x_prosper_secret != SECRET:
        raise HTTPException(status_code=401, detail="Unauthorized")

    builder = request.app.state.builder

    async def _event_gen():
        last_count = 0
        while True:
            if await request.is_disconnected():
                break

            job = builder.get(job_id)
            if job is None:
                yield f"data: {_json.dumps({'error': 'job not found', 'done': True})}\n\n"
                break

            new_events = job.events[last_count:]
            for evt in new_events:
                yield f"data: {_json.dumps(evt)}\n\n"
            last_count = len(job.events)

            if job.status in ("success", "failed", "cancelled"):
                yield f"data: {_json.dumps({'type': 'done', 'status': job.status, 'message': job.final_summary, 'done': True})}\n\n"
                break

            await asyncio.sleep(0.25)

    return _StreamingResponse(
        _event_gen(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


import asyncio
from contextlib import suppress

def _install_builder_hook(app):
    from core.builder import Builder
    original_run = Builder._run

    async def patched_run(self, job, project_name, *, run_install, run_smoke, max_iterations):
        await original_run(self, job, project_name, run_install=run_install, run_smoke=run_smoke, max_iterations=max_iterations)
        if job.status != "success":
            return
        asyncio.create_task(_harvest_build_skill(job))
        try:
            project = self.projects.load_project(job.project_id)
            if not project:
                return
            workspace_dir = os.getenv("PROSPER_WORKSPACE_DIR", os.path.join(os.path.dirname(__file__), "..", "data", "workspace"))
            test_result = await _run_project_test(os.path.join(workspace_dir, "projects", job.project_id))
            job.context["terminal_test"] = test_result
            files = [{"path": k, "content": v.content} for k, v in project.files.items()]
            tg_link = await _deliver_build(job.project_id, project.name, files, app.state.deep)
            job.context["telegram_zip"] = tg_link
            gh_link = await _push_to_github(project.name, files, app.state)
            if gh_link:
                job.context["github_repo"] = gh_link
                try:
                    await app.state.deep.send_text_note(f"🔗 GitHub Repo: {gh_link}")
                except Exception:
                    pass
            project.context["build_job"] = job.to_dict()
            self.projects.save_project(project)
        except Exception as e:
            print(f"Post‑build hook failed: {e}")

    Builder._run = patched_run


async def _harvest_build_skill(job) -> None:
    """Fire-and-forget skill harvest for a completed build job."""
    try:
        from core.skill_harvester import maybe_harvest_skill
        iterations = job.to_dict().get("iterations", [])
        steps = [f"{it.get('phase','?')}: {(it.get('notes') or '')[:200]}" for it in iterations]
        await maybe_harvest_skill(
            task_type="build",
            goal=job.goal,
            steps=steps,
            result=(job.final_summary or "")[:400],
        )
    except Exception as e:
        print(f"[build] Skill harvest failed (non-fatal): {e}")

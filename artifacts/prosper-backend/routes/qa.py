"""
Commandment 20 — /qa (QUALITY ASSURANCE)
=========================================
Generate and run tests for projects in Prosper's project memory.
Three flavours:

  - unit  : pytest (Python) or jest (JS) tests against an existing file
  - e2e   : Playwright spec against a URL
  - load  : k6 script for a target URL + RPS

Execution is gated by PROSPER_ALLOW_QA_RUN=true (defence in depth, since
running LLM-generated tests means executing LLM-generated code). When
allowed, tests run in a temp dir with the same RLIMIT preexec_fn used by
the verifier.

Endpoints:
    POST /qa/generate/unit     code -> unit tests, written into project
    POST /qa/generate/e2e      url  -> playwright spec, written into project
    POST /qa/generate/load     url  -> k6 script, written into project
    POST /qa/run               run a saved test file (gated)
"""
from __future__ import annotations

import os
import subprocess
import tempfile
from typing import Any, Dict, Optional

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field

from core.llm import llm_call
from core.project_memory import Project, ProjectFile, ProjectMemory
from core.verifier import _preexec_limits  # reuse the RLIMIT preexec

router = APIRouter()


def _exec_allowed() -> bool:
    return os.getenv("PROSPER_ALLOW_QA_RUN", "false").strip().lower() in ("1", "true", "yes")


# ── Schemas ───────────────────────────────────────────────
class UnitGenRequest(BaseModel):
    project_id: str
    target_path: Optional[str] = None        # file in the project to test
    spec: Optional[str] = None               # free-form description if no path
    framework: str = Field("pytest", pattern=r"^(pytest|jest)$")


class E2EGenRequest(BaseModel):
    project_id: Optional[str] = None
    url: str
    scenario: str = Field(..., min_length=10, max_length=2000)


class LoadGenRequest(BaseModel):
    project_id: Optional[str] = None
    url: str
    rps: int = Field(20, ge=1, le=2000)
    duration_s: int = Field(30, ge=5, le=600)


class RunRequest(BaseModel):
    project_id: str
    test_path: str
    framework: str = Field("pytest", pattern=r"^(pytest|jest|playwright|k6)$")
    timeout_s: int = Field(120, ge=5, le=900)


# ── Prompts ───────────────────────────────────────────────
PYTEST_SYSTEM = """You write thorough pytest tests.
Output ONLY runnable Python — one file. No prose, no fences.
Cover happy path + at least 3 edge cases. Use parametrize where it
shrinks code. Stub external services with monkeypatch / unittest.mock."""

JEST_SYSTEM = """You write thorough Jest tests.
Output ONLY one runnable JavaScript file. No prose, no fences.
Cover happy path + at least 3 edge cases. Mock fetch / network calls."""

PLAYWRIGHT_SYSTEM = """You write Playwright e2e tests in TypeScript.
Output ONLY one runnable .spec.ts file using @playwright/test.
Use accessible selectors (getByRole, getByLabel) — never brittle CSS.
Wait for network idle before assertions. Cover the scenario end-to-end."""

K6_SYSTEM = """You write k6 load test scripts.
Output ONLY one runnable JavaScript file using `import http from 'k6/http'`.
Configure stages/RPS as requested. Add a check for status === 200 and
a response-time threshold."""


# ── Helpers ───────────────────────────────────────────────
def _save(project: Project, pm: ProjectMemory, path: str, content: str) -> Dict[str, Any]:
    project.add_file(ProjectFile(path=path, content=content))
    pm.save_project(project)
    return {"file": path, "bytes": len(content), "preview": content[:400]}


def _materialise(project: Project) -> str:
    """Write the project files to a temp dir and return the dir."""
    root = tempfile.mkdtemp(prefix="prosper-qa-")
    for path, f in project.files.items():
        full = os.path.join(root, path)
        os.makedirs(os.path.dirname(full) or root, exist_ok=True)
        with open(full, "w") as fh:
            fh.write(f.content)
    return root


# ── Generators ────────────────────────────────────────────
@router.post("/generate/unit", summary="Generate unit tests for a file in a project")
async def generate_unit(req: UnitGenRequest, request: Request):
    pm: ProjectMemory = request.app.state.projects
    project = pm.load_project(req.project_id)
    if not project:
        raise HTTPException(404, "Unknown project")

    target_src = ""
    if req.target_path:
        f = project.get_file(req.target_path)
        if not f:
            raise HTTPException(404, f"No such file in project: {req.target_path}")
        target_src = f.content

    user = f"Source under test (path={req.target_path or '(none)'}):\n{target_src}\n\nSpec: {req.spec or 'comprehensive coverage'}"
    sys  = PYTEST_SYSTEM if req.framework == "pytest" else JEST_SYSTEM
    code = (await llm_call(user, system=sys, mode="default", temperature=0.2)).strip()
    if not code:
        raise HTTPException(502, "LLM returned empty test code")

    suffix = "_test.py" if req.framework == "pytest" else ".test.js"
    base   = (req.target_path or req.spec or "module").rsplit("/", 1)[-1].rsplit(".", 1)[0]
    out    = f"tests/{req.framework}/{base}{suffix}"
    return _save(project, pm, out, code)


@router.post("/generate/e2e", summary="Generate a Playwright spec for a URL")
async def generate_e2e(req: E2EGenRequest, request: Request):
    pm: ProjectMemory = request.app.state.projects
    project = pm.load_project(req.project_id) if req.project_id else None
    if req.project_id and not project:
        raise HTTPException(404, "Unknown project")

    user = f"Target URL: {req.url}\n\nScenario:\n{req.scenario}"
    spec = (await llm_call(user, system=PLAYWRIGHT_SYSTEM, mode="default", temperature=0.2)).strip()
    if not spec:
        raise HTTPException(502, "LLM returned empty spec")

    if not project:
        return {"file": None, "code": spec}
    base = req.scenario.split(".")[0][:40].lower().replace(" ", "_")
    out  = f"tests/e2e/{base or 'flow'}.spec.ts"
    return _save(project, pm, out, spec)


@router.post("/generate/load", summary="Generate a k6 load test script")
async def generate_load(req: LoadGenRequest, request: Request):
    pm: ProjectMemory = request.app.state.projects
    project = pm.load_project(req.project_id) if req.project_id else None
    if req.project_id and not project:
        raise HTTPException(404, "Unknown project")

    user = (
        f"URL: {req.url}\n"
        f"Target throughput: {req.rps} requests/second\n"
        f"Duration: {req.duration_s} seconds\n"
        f"Use a stages config that ramps to the target over 10s, holds, then ramps down."
    )
    code = (await llm_call(user, system=K6_SYSTEM, mode="default", temperature=0.2)).strip()
    if not code:
        raise HTTPException(502, "LLM returned empty k6 script")

    if not project:
        return {"file": None, "code": code}
    out = f"tests/load/{req.url.replace('://', '_').replace('/', '_')[:60]}.k6.js"
    return _save(project, pm, out, code)


# ── Runner ────────────────────────────────────────────────
@router.post("/run", summary="Run a saved test (gated by PROSPER_ALLOW_QA_RUN)")
async def run(req: RunRequest, request: Request):
    if not _exec_allowed():
        raise HTTPException(403, "QA execution disabled. Set PROSPER_ALLOW_QA_RUN=true to enable.")

    pm: ProjectMemory = request.app.state.projects
    project = pm.load_project(req.project_id)
    if not project:
        raise HTTPException(404, "Unknown project")
    if req.test_path not in project.files:
        raise HTTPException(404, f"No such file in project: {req.test_path}")

    workdir = _materialise(project)

    cmd_map = {
        "pytest":     ["python", "-m", "pytest", "-q", req.test_path],
        "jest":       ["npx", "--yes", "jest", "--silent", req.test_path],
        "playwright": ["npx", "--yes", "playwright", "test", req.test_path],
        "k6":         ["k6", "run", req.test_path],
    }
    cmd = cmd_map[req.framework]

    # Strip env: no API keys, no secrets bleed into LLM-generated code.
    safe_env = {"PATH": os.environ.get("PATH", ""), "HOME": workdir, "LANG": "C.UTF-8"}
    try:
        proc = subprocess.run(
            cmd, cwd=workdir, env=safe_env, capture_output=True, text=True,
            timeout=req.timeout_s, preexec_fn=_preexec_limits(),
        )
        return {
            "framework":   req.framework,
            "exit_code":   proc.returncode,
            "passed":      proc.returncode == 0,
            "stdout":      proc.stdout[-4000:],
            "stderr":      proc.stderr[-4000:],
        }
    except FileNotFoundError as e:
        raise HTTPException(500, f"Runner not installed on host: {cmd[0]} ({e})")
    except subprocess.TimeoutExpired:
        raise HTTPException(504, f"Test exceeded {req.timeout_s}s wall-clock limit")

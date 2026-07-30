"""
Iterative Project Builder
=========================
V3.01 — Rich animation events, skill injection, real test runner, Node.js agent screenshot.

Flow:

    1. ARCHITECT
       Ask the planning model for a structured plan: tech choice, file list,
       dependencies, data model. Returned as JSON so we can reason over it.
       ← Skill injection: prior successful patterns are prepended to the prompt.

    2. SCAFFOLD
       Ask the coding model to produce *every* file from the plan in one
       pass, using the same `=== FILE: path ===` delimiter that scaffold.py
       and patcher.py both speak.
       ← Emits per-file events: "Making <filename>"

    3. VERIFY → DIAGNOSE → PATCH (loop)
       Materialise to disk, run static + (optionally) install + smoke checks,
       feed any failures back to the model along with a fresh dump of the
       current code, and apply the returned patch.
       ← Emits "Installing deps...", "Testing...", per-patch file events.

State is exposed via a per-project `BuildJob` object that lives in memory and
is also persisted as the `build_history` field on the Project itself, so the
UI can render progress and the user can audit every iteration.
"""

from __future__ import annotations

import asyncio
import json
import os
import re
import uuid
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from core import budget, indexer, patcher, verifier
from core.idempotency import cache as idem_cache
from core.llm import llm_call
from core.project_memory import Project, ProjectFile, ProjectMemory


MAX_ITER = int(os.getenv("PROSPER_BUILDER_MAX_ITER", "8"))
MAX_PATCH_FILES = int(os.getenv("PROSPER_BUILDER_MAX_PATCH_FILES", "30"))
RETAIN_JOBS = int(os.getenv("PROSPER_BUILDER_RETAIN_JOBS", "50"))
ALLOW_EXEC_DEFAULT = os.getenv("PROSPER_BUILDER_ALLOW_EXEC", "0") == "1"
AGENT_URL = os.getenv("AGENT_SERVICE_URL", "http://localhost:3001")


def _utcnow_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


# ── Data ───────────────────────────────────────────────────────
@dataclass
class IterationLog:
    iter: int
    phase: str             # "architect" | "scaffold" | "verify" | "patch"
    started_at: str
    ended_at: str
    notes: str = ""
    files_changed: List[str] = field(default_factory=list)
    verifier_summary: str = ""
    verifier_passed: Optional[bool] = None


@dataclass
class BuildEvent:
    time: str
    type: str     # architect | scaffold | file | install | test | patch | success | error | info | screenshot
    message: str
    detail: str = ""


@dataclass
class BuildJob:
    id: str
    project_id: str
    goal: str
    status: str = "pending"   # pending | running | success | failed | cancelled
    started_at: str = field(default_factory=_utcnow_iso)
    ended_at: Optional[str] = None
    architecture: Dict[str, Any] = field(default_factory=dict)
    iterations: List[IterationLog] = field(default_factory=list)
    final_summary: str = ""
    budget: Dict[str, Any] = field(default_factory=dict)
    # V3.01: Rich animation events and live phase tracking
    events: List[Dict[str, Any]] = field(default_factory=list)
    current_phase: str = ""
    current_file: str = ""

    def to_dict(self) -> Dict[str, Any]:
        d = asdict(self)
        return d


# ── Event emitter ──────────────────────────────────────────────
def _emit(job: BuildJob, event_type: str, message: str, detail: str = "") -> None:
    """Append a rich animation event to the job's event stream."""
    job.events.append({
        "time": _utcnow_iso(),
        "type": event_type,
        "message": message,
        "detail": detail,
    })
    job.current_phase = event_type
    if event_type == "file":
        job.current_file = message


# ── Prompts ────────────────────────────────────────────────────
_ARCHITECT_SYSTEM = """You are Prosper's Architect.
Given a build goal, return a STRICT JSON object describing the smallest
working project that satisfies it. No prose, no markdown fences."""

_ARCHITECT_USER_TEMPLATE = """Build goal:
{goal}

Constraints:
- Pick exactly ONE tech stack. Prefer: python+fastapi, node+express, plain html/js, or python single-file CLI.
- The output must be runnable with one command after `pip install` or `npm install`.
- Include a top-level entrypoint named main.py / server.py / index.js / app.js.
- Keep the file list short — 4 to 12 files, no more.
- List ONLY direct runtime dependencies, with pinned versions if you can.

Return JSON shaped exactly like this (no extra keys):
{{
  "stack": "python+fastapi" | "node+express" | "html+js" | "python+cli",
  "summary": "<one sentence describing what gets built>",
  "entrypoint": "<filename>",
  "run_command": "<shell command after install>",
  "dependencies": ["pkg==ver", ...],
  "files": [
    {{"path": "main.py", "purpose": "what this file does"}},
    ...
  ]
}}"""

_SCAFFOLD_SYSTEM = """You are Prosper's Scaffolder.
Output every file in the plan in ONE response, using exactly this delimiter:

=== FILE: <relative/path> ===
```<lang>
<full file contents>
```

Rules:
- No prose between or around blocks.
- Every path in the architecture's `files` list must appear.
- Code must be production-quality and runnable as-is.
- For Python: include shebang only on CLI entrypoints; don't echo secrets.
- For Node: target modern Node (>=18); use ES modules only if package.json says "type": "module".
- For requirements.txt / package.json: include EVERY dependency you import.
- Always include a tests/ directory with at least one test file (pytest for Python, jest for Node)."""

_SCAFFOLD_USER_TEMPLATE = """Goal:
{goal}

Architecture:
{architecture_json}

Now emit every file."""

_PATCH_SYSTEM = """You are Prosper's Patcher.
You will be shown the current state of a project and a verifier failure.
Return a patch — a series of FILE blocks (full new contents) and/or DELETE
blocks — that fixes the failure WITHOUT breaking anything else.

Rules:
- ONLY emit files you actually need to change. Do not re-emit unchanged files.
- Use the exact delimiter:

=== FILE: <relative/path> ===
```<lang>
<full new contents>
```

  or:

=== DELETE: <relative/path> ===

- No prose. No explanations. No diff markers (---, +++, @@).
- Address the ROOT CAUSE, not the symptom. If the import is wrong, fix the
  import; don't catch the exception."""

_PATCH_USER_TEMPLATE = """Build goal:
{goal}

Verifier output (this is what you must fix):
---
{verifier_summary}
---

Likely-failing files (focus your patch here, but you may touch others):
{failing_files}

Current project tree:
{tree}

Current project source (relevant excerpts):
{dump}

Now emit ONLY the FILE/DELETE blocks needed to fix the failure."""


# ── Builder ────────────────────────────────────────────────────
class Builder:
    """One Builder per AutonomousRunner instance is plenty.

    Concurrency is handled at the BuildJob level: each `start()` returns a
    job id immediately and the actual work runs as an asyncio task.
    """

    def __init__(self, projects: ProjectMemory):
        self.projects = projects
        self._jobs: Dict[str, BuildJob] = {}
        self._tasks: Dict[str, asyncio.Task] = {}

    # ── Public API ─────────────────────────────────────────────
    def start(
        self,
        goal: str,
        project_name: str,
        *,
        run_install: bool = False,
        run_smoke: bool = False,
        max_iterations: Optional[int] = None,
        allow_exec: Optional[bool] = None,
        idempotency_key: Optional[str] = None,
    ) -> BuildJob:
        if idempotency_key:
            cached = idem_cache().get("build", idempotency_key)
            if cached and cached in self._jobs:
                return self._jobs[cached]

        project_id = str(uuid.uuid4())
        job = BuildJob(id=str(uuid.uuid4()), project_id=project_id, goal=goal)
        self._jobs[job.id] = job
        self._gc_jobs()
        if idempotency_key:
            idem_cache().put("build", idempotency_key, job.id)

        effective_allow = ALLOW_EXEC_DEFAULT if allow_exec is None else bool(allow_exec)

        self._tasks[job.id] = asyncio.create_task(
            self._run(
                job,
                project_name,
                run_install=run_install and effective_allow,
                run_smoke=run_smoke and effective_allow,
                max_iterations=max_iterations or MAX_ITER,
            )
        )
        return job

    def get(self, job_id: str) -> Optional[BuildJob]:
        return self._jobs.get(job_id)

    def list(self) -> List[BuildJob]:
        return list(self._jobs.values())

    async def cancel(self, job_id: str) -> bool:
        task = self._tasks.get(job_id)
        if not task or task.done():
            return False
        task.cancel()
        job = self._jobs[job_id]
        job.status = "cancelled"
        job.ended_at = _utcnow_iso()
        return True

    # ── Internal ───────────────────────────────────────────────
    def _gc_jobs(self) -> None:
        if len(self._jobs) <= RETAIN_JOBS:
            return
        terminal = ("success", "failed", "cancelled")
        completed = [
            (jid, j) for jid, j in self._jobs.items()
            if j.status in terminal and j.ended_at
        ]
        completed.sort(key=lambda kv: kv[1].ended_at or "")
        for jid, _ in completed:
            if len(self._jobs) <= RETAIN_JOBS:
                break
            self._jobs.pop(jid, None)
            self._tasks.pop(jid, None)

    async def _budgeted_call(self, job: BuildJob, prompt: str, **kwargs) -> str:
        if not budget.allow(job.id, prompt_chars=len(prompt or "")):
            snap = budget.snapshot(job.id)
            raise RuntimeError(f"LLM budget exceeded: {snap.get('abort_reason')}")
        result = await llm_call(prompt, **kwargs)
        budget.record(job.id, response_chars=len(result or ""))
        return result

    # ── Inner loop ─────────────────────────────────────────────
    async def _run(self, job: BuildJob, project_name: str, *, run_install: bool, run_smoke: bool, max_iterations: int) -> None:
        job.status = "running"
        _emit(job, "info", f"🚀 Starting build: {job.goal[:80]}")
        try:
            # 1. ARCHITECT
            arch = await self._architect(job)
            job.architecture = arch

            # 2. INITIAL PROJECT + SCAFFOLD
            project = Project(
                id=job.project_id,
                name=project_name,
                goal=job.goal,
                description=arch.get("summary", ""),
            )
            await self._scaffold(job, project, arch)
            self.projects.save_project(project)

            # 3. VERIFY → PATCH loop
            for i in range(1, max_iterations + 1):
                if budget.get(job.id).aborted:
                    job.status = "failed"
                    job.final_summary = f"Aborted by budget cap on iter {i}: {budget.snapshot(job.id).get('abort_reason')}"
                    _emit(job, "error", f"❌ Budget cap hit on iteration {i}")
                    break

                report = await self._verify_and_log(job, project, run_install=run_install, run_smoke=run_smoke, iter_no=i)
                if report.all_passed:
                    job.status = "success"
                    job.final_summary = f"All {len(report.checks)} verifier checks passed after {i} iteration(s)."
                    _emit(job, "success", f"✅ Build successful! {len(report.checks)} checks passed in {i} iteration(s).")
                    # V3.01: Take a Node.js agent screenshot if it's a web project
                    await self._maybe_screenshot(job, project, arch)
                    break

                if i == max_iterations:
                    job.status = "failed"
                    job.final_summary = f"Hit max_iterations={max_iterations} without passing all checks. Last report:\n{report.summary}"
                    _emit(job, "error", f"❌ Max iterations ({max_iterations}) reached. Build failed.")
                    break

                await self._patch(job, project, report, iter_no=i)
                self.projects.save_project(project)
            else:
                job.status = "failed"
                job.final_summary = "Loop exited without verdict."
                _emit(job, "error", "❌ Build loop exited without verdict.")

            project.context["build_job"] = job.to_dict()
            self.projects.save_project(project)

        except asyncio.CancelledError:
            job.status = "cancelled"
            job.final_summary = "Build cancelled by user."
            _emit(job, "error", "🛑 Build cancelled.")
            raise
        except Exception as exc:
            job.status = "failed"
            job.final_summary = f"Builder crashed: {type(exc).__name__}: {exc}"
            _emit(job, "error", f"💥 Build crashed: {type(exc).__name__}: {str(exc)[:200]}")
        finally:
            job.ended_at = _utcnow_iso()
            job.budget = budget.snapshot(job.id)

    # ── Phases ─────────────────────────────────────────────────
    async def _architect(self, job: BuildJob) -> Dict[str, Any]:
        log = IterationLog(iter=0, phase="architect", started_at=_utcnow_iso(), ended_at="")
        _emit(job, "architect", "🏗️ Architecting project structure...", f"Goal: {job.goal[:120]}")
        try:
            # V3.01: Inject prior successful skills into the architect prompt
            try:
                from core.skill_injector import get_skill_context
                skill_ctx = await get_skill_context(job.goal, top_k=3)
                if skill_ctx:
                    _emit(job, "info", "🧠 Injecting relevant skills from memory...")
                    arch_system = _ARCHITECT_SYSTEM + skill_ctx
                else:
                    arch_system = _ARCHITECT_SYSTEM
            except Exception:
                arch_system = _ARCHITECT_SYSTEM

            prompt = _ARCHITECT_USER_TEMPLATE.format(goal=job.goal)
            raw = await self._budgeted_call(
                job, prompt,
                system=arch_system,
                mode="plan",
                json_mode=True,
            )
            arch = _safe_json(raw) or {}
            if not arch.get("files"):
                prompt2 = prompt + "\n\nReminder: include a non-empty `files` list."
                raw = await self._budgeted_call(
                    job, prompt2,
                    system=arch_system,
                    mode="plan",
                    json_mode=True,
                )
                arch = _safe_json(raw) or {}
            log.notes = f"stack={arch.get('stack')}, files={len(arch.get('files', []))}"
            files_planned = arch.get("files", [])
            _emit(
                job, "info",
                f"📋 Architecture ready: {arch.get('stack','?')} — {len(files_planned)} files planned",
                f"Stack: {arch.get('stack')}, Entrypoint: {arch.get('entrypoint')}, Deps: {len(arch.get('dependencies', []))}"
            )
            return arch
        finally:
            log.ended_at = _utcnow_iso()
            job.iterations.append(log)

    async def _scaffold(self, job: BuildJob, project: Project, arch: Dict[str, Any]) -> None:
        log = IterationLog(iter=0, phase="scaffold", started_at=_utcnow_iso(), ended_at="")
        _emit(job, "scaffold", "✍️ Scaffolding all project files...")
        try:
            prompt = _SCAFFOLD_USER_TEMPLATE.format(
                goal=job.goal,
                architecture_json=json.dumps(arch, indent=2),
            )
            raw = await self._budgeted_call(
                job, prompt,
                system=_SCAFFOLD_SYSTEM,
                mode="code",
            )
            result = patcher.apply(project, raw)
            log.files_changed = result.changed_paths
            log.notes = f"created {len(result.ops)} files"
            if not result.ops:
                log.notes = f"FAILED to parse any files from scaffold response. Rejected: {result.rejected}"
                _emit(job, "error", "⚠️ Scaffold produced 0 files — retrying next iteration.")
            else:
                # V3.01: Emit per-file creation events
                for path in result.changed_paths[:20]:
                    _emit(job, "file", f"📄 Making {path}", f"Created {path}")
                if len(result.changed_paths) > 20:
                    _emit(job, "info", f"... and {len(result.changed_paths) - 20} more files")
                _emit(job, "info", f"✅ Scaffolded {len(result.ops)} files successfully")
        finally:
            log.ended_at = _utcnow_iso()
            job.iterations.append(log)

    async def _verify_and_log(self, job: BuildJob, project: Project, *, run_install: bool, run_smoke: bool, iter_no: int) -> verifier.VerifyReport:
        log = IterationLog(iter=iter_no, phase="verify", started_at=_utcnow_iso(), ended_at="")
        _emit(job, "test", f"🔍 Verifying project (iteration {iter_no})...")
        if run_install:
            _emit(job, "install", "📦 Installing dependencies...")
        try:
            report = await verifier.verify(
                project,
                run_install=run_install,
                run_smoke=run_smoke,
                run_tests=run_install,  # V3.01: run actual tests when exec is enabled
            )
            log.verifier_summary = report.summary
            log.verifier_passed = report.all_passed
            log.notes = f"language={report.language}, entrypoint={report.entrypoint}, checks={len(report.checks)}, passed={report.all_passed}"

            # V3.01: Emit per-check results with animation
            for check in report.checks:
                icon = "✅" if check.passed else "❌"
                _emit(
                    job,
                    "test" if "test" in check.name else ("install" if "install" in check.name else "info"),
                    f"{icon} {check.name}: {'PASS' if check.passed else 'FAIL'}",
                    check.detail[:300] if not check.passed else check.detail[:100],
                )

            if report.all_passed:
                _emit(job, "success", f"✅ All checks passed on iteration {iter_no}")
            else:
                failed = [c.name for c in report.checks if not c.passed]
                _emit(job, "info", f"⚠️ Failed checks: {', '.join(failed)} — patching...")
            return report
        finally:
            log.ended_at = _utcnow_iso()
            job.iterations.append(log)

    async def _patch(self, job: BuildJob, project: Project, report: verifier.VerifyReport, *, iter_no: int) -> None:
        log = IterationLog(iter=iter_no, phase="patch", started_at=_utcnow_iso(), ended_at="")
        _emit(job, "patch", f"🔧 Patching errors (iteration {iter_no})...")
        try:
            failing_files = sorted({f for c in report.checks if not c.passed for f in c.failing_files})
            tree = indexer.tree(project)
            if failing_files:
                full_dump = indexer.dump(project, only=failing_files, max_bytes_per_file=12_000)
                rest_dump = indexer.dump(project, max_bytes_per_file=2_000, total_budget=30_000)
                dump = full_dump + "\n\n--- (rest of project, abbreviated) ---\n" + rest_dump
            else:
                dump = indexer.dump(project)

            prompt = _PATCH_USER_TEMPLATE.format(
                goal=job.goal,
                verifier_summary=report.summary,
                failing_files="\n".join(failing_files) if failing_files else "(none reported)",
                tree=tree,
                dump=dump,
            )
            raw = await self._budgeted_call(
                job, prompt,
                system=_PATCH_SYSTEM,
                mode="code",
                max_tokens=8000,
            )
            result = patcher.apply(project, raw)
            log.files_changed = result.changed_paths
            if not result.ops:
                log.notes = f"patch produced 0 ops. Rejected: {result.rejected}. (Builder will try again next iteration.)"
                _emit(job, "info", "⚠️ Patch produced 0 operations — will retry with fresh prompt.")
            elif len(result.ops) > MAX_PATCH_FILES:
                log.notes = f"WARNING: patch touched {len(result.ops)} files (cap={MAX_PATCH_FILES}). Allowed but suspicious."
                _emit(job, "info", f"⚠️ Large patch: {len(result.ops)} files touched.")
            else:
                log.notes = f"applied {len(result.ops)} ops"
                # V3.01: emit per-file patch events
                for path in result.changed_paths[:15]:
                    _emit(job, "file", f"✏️ Updating {path}", f"Patched in iteration {iter_no}")
                _emit(job, "info", f"🔧 Applied {len(result.ops)} fix(es)")
        finally:
            log.ended_at = _utcnow_iso()
            job.iterations.append(log)

    async def _maybe_screenshot(self, job: BuildJob, project: Project, arch: Dict[str, Any]) -> None:
        """V3.01: After a successful build, use the Node.js agent to screenshot a running web app."""
        stack = (arch or {}).get("stack", "")
        is_web = stack in ("node+express", "html+js", "python+fastapi")
        if not is_web:
            return
        _emit(job, "screenshot", "📸 Using browser agent to verify UI...")
        try:
            import httpx
            # Start the app on a test port and screenshot it via the agent
            probe_url = "http://localhost:3000"  # default smoke port
            async with httpx.AsyncClient(timeout=5.0) as client:
                try:
                    r = await client.post(
                        f"{AGENT_URL}/screenshot",
                        json={"url": probe_url, "wait_ms": 1000},
                        headers={"X-Prosper-Secret": os.getenv("PROSPER_SECRET_KEY", "")},
                    )
                    if r.status_code == 200:
                        data = r.json()
                        screenshot_url = data.get("url") or data.get("path", "")
                        _emit(job, "screenshot", f"📸 Screenshot captured: {screenshot_url}", screenshot_url)
                        job.architecture["screenshot_url"] = screenshot_url
                except Exception:
                    _emit(job, "info", "📸 Screenshot skipped — agent unavailable (start agent service for visual verification)")
        except Exception:
            pass  # Screenshot is non-critical, never fail the build


# ── Helpers ────────────────────────────────────────────────────
_JSON_FENCE = re.compile(r"```(?:json)?\s*(.*?)```", re.DOTALL)


def _safe_json(text: str) -> Optional[Dict[str, Any]]:
    """LLMs love wrapping JSON in fences and prose. Strip both."""
    if not text:
        return None
    candidates: List[str] = []
    m = _JSON_FENCE.search(text)
    if m:
        candidates.append(m.group(1).strip())
    candidates.append(text.strip())
    s = text.find("{")
    e = text.rfind("}")
    if s != -1 and e != -1 and e > s:
        candidates.append(text[s : e + 1])

    for c in candidates:
        try:
            obj = json.loads(c)
            if isinstance(obj, dict):
                return obj
        except json.JSONDecodeError:
            continue
    return None

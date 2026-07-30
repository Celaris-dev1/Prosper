"""
Intent Router — Prosper 3.12
==============================
Reads any plain-English multi-step goal and decomposes it into an ordered
pipeline of typed Prosper steps, then executes them sequentially — passing
context from each step into the next.

Supported step types:
  research   → /search  (web crawl + synthesis)
  think      → /think   (OODA planning / reasoning)
  build      → /build/start  (iterative code builder)
  write      → /chat    (LLM writing mode)
  analyze    → /analyze
  remember   → /remember (store to memory)

Usage:
  router = IntentRouter(base_url="http://localhost:8000", secret="...")
  async for event in router.run("Research ... build ... tweet ..."):
      print(event)
"""
from __future__ import annotations

import json
import re
import uuid
import asyncio
import httpx
from typing import AsyncGenerator, Optional

_DECOMPOSE_SYSTEM = """You are Prosper's Intent Router. Your job is to read a
plain-English multi-step goal and decompose it into an ordered JSON pipeline
of typed steps that Prosper can execute sequentially.

STEP TYPES (use exactly these strings):
  "research"  — web search + synthesis (use for: research, find, look up, trending, analyse market)
  "think"     — LLM reasoning/planning (use for: decide, pick, choose, plan, figure out)
  "build"     — iterative code builder (use for: build, create, make, develop, code, implement)
  "write"     — LLM writing/content (use for: write, draft, compose, generate text/tweets/copy)
  "analyze"   — deep analysis of data or content
  "remember"  — store a result to long-term memory

CONTEXT PASSING:
  Each step may reference previous step outputs using {{step_N_output}} placeholder.
  Use these in the "goal" field to chain context forward.

Return ONLY a JSON array — no prose, no markdown fences:
[
  {
    "step": 1,
    "type": "research|think|build|write|analyze|remember",
    "title": "Short human-readable title",
    "goal": "Specific goal for this step. Use {{step_N_output}} to reference prior results.",
    "project_name": "kebab-case-name-if-build-step-else-null"
  }
]

Rules:
- Maximum 8 steps
- Build steps MUST have a non-null project_name (kebab-case, max 40 chars)
- Keep each step's goal focused and specific
- Think steps should summarise/select from prior research before building
- Always end with all deliverables captured
"""


def _extract_json_array(text: str) -> list:
    text = text.strip()
    fence = re.search(r"```(?:json)?\s*(\[.*?\])\s*```", text, re.DOTALL)
    if fence:
        return json.loads(fence.group(1))
    start = text.find("[")
    end = text.rfind("]")
    if start == -1 or end == -1:
        raise ValueError(f"No JSON array found in LLM response: {text[:400]}")
    return json.loads(text[start: end + 1])


async def _llm_decompose(goal: str, llm_call_fn) -> list[dict]:
    """Ask the LLM to turn a plain-English goal into a typed pipeline."""
    raw = await llm_call_fn(
        goal,
        system=_DECOMPOSE_SYSTEM,
        mode="plan",
    )
    steps = _extract_json_array(raw)
    if not isinstance(steps, list) or not steps:
        raise ValueError("Decomposition returned empty pipeline")
    for i, s in enumerate(steps):
        s["step"] = i + 1
        if "type" not in s:
            raise ValueError(f"Step {i+1} missing 'type' field")
        if "goal" not in s:
            raise ValueError(f"Step {i+1} missing 'goal' field")
    return steps


def _interpolate(text: str, context: dict[str, str]) -> str:
    """Replace {{step_N_output}} placeholders with actual outputs."""
    for key, value in context.items():
        placeholder = "{{" + key + "}}"
        if placeholder in text:
            truncated = value[:3000] + "…" if len(value) > 3000 else value
            text = text.replace(placeholder, truncated)
    return text


class IntentRouter:
    """
    Executes a natural language multi-step goal by:
    1. Decomposing it into typed steps via LLM
    2. Calling the appropriate Prosper endpoint for each step
    3. Passing context forward between steps
    4. Yielding SSE-style dicts for live UI updates
    """

    def __init__(
        self,
        base_url: str,
        secret: str,
        llm_call_fn=None,
        timeout: float = 300.0,
    ):
        self.base_url = base_url.rstrip("/")
        self.secret = secret
        self._llm_call = llm_call_fn
        self.timeout = timeout
        self._headers = {
            "Content-Type": "application/json",
            "X-Prosper-Secret": secret,
        }
        self._client = httpx.AsyncClient(timeout=httpx.Timeout(timeout), headers=self._headers)

    async def run(self, goal: str) -> AsyncGenerator[dict, None]:
        """
        Async generator — yields progress events as dicts:
          {"event": "decomposed",  "steps": [...]}
          {"event": "step_start",  "step": N, "type": "...", "title": "..."}
          {"event": "step_done",   "step": N, "output": "..."}
          {"event": "step_error",  "step": N, "error": "..."}
          {"event": "done",        "results": {...}}
          {"event": "error",       "error": "..."}
        """
        run_id = uuid.uuid4().hex[:8]

        try:
            steps = await _llm_decompose(goal, self._llm_call)
        except Exception as e:
            yield {"event": "error", "error": f"Decomposition failed: {e}"}
            return

        yield {"event": "decomposed", "run_id": run_id, "steps": steps}

        context: dict[str, str] = {}
        results: dict[int, str] = {}

        for step in steps:
            n = step["step"]
            stype = step["type"]
            title = step.get("title", stype)
            raw_goal = step["goal"]
            project_name = step.get("project_name") or f"prosper-run-{run_id}"

            resolved_goal = _interpolate(raw_goal, context)

            yield {"event": "step_start", "step": n, "type": stype, "title": title, "goal": resolved_goal}

            try:
                output = await self._execute_step(stype, resolved_goal, project_name)
                context[f"step_{n}_output"] = output
                results[n] = output
                yield {"event": "step_done", "step": n, "type": stype, "title": title, "output": output[:1500]}
            except Exception as e:
                yield {"event": "step_error", "step": n, "type": stype, "error": str(e)}
                # Do not set context for failed steps to avoid poisoning subsequent steps

        yield {"event": "done", "run_id": run_id, "step_count": len(steps), "results": {str(k): v[:800] for k, v in results.items()}}

    async def _execute_step(self, stype: str, goal: str, project_name: str) -> str:
        dispatch = {
            "research": self._step_research,
            "think":    self._step_think,
            "build":    self._step_build,
            "write":    self._step_write,
            "analyze":  self._step_analyze,
            "remember": self._step_remember,
        }
        fn = dispatch.get(stype, self._step_write)
        return await fn(goal, project_name)

    async def _post(self, path: str, body: dict) -> dict:
        resp = await self._client.post(
            f"{self.base_url}{path}",
            json=body,
            headers=self._headers,
        )
        if resp.status_code >= 400:
            # Log response body for debugging 4xx/5xx errors
            try:
                error_body = resp.json()
            except Exception:
                error_body = resp.text
            import logging
            logging.error(f"HTTP {resp.status_code} from {path}: {error_body}")
        resp.raise_for_status()
        return resp.json()

    async def _step_research(self, goal: str, _project_name: str) -> str:
        data = await self._post("/search", {
            "query": goal,
            "depth": "Standard",
            "synthesize": True,
            "max_sources": 6,
        })
        return data.get("synthesis") or data.get("result") or data.get("response") or json.dumps(data)[:2000]

    async def _step_think(self, goal: str, _project_name: str) -> str:
        data = await self._post("/think", {"goal": goal})
        return data.get("plan") or data.get("response") or data.get("output") or json.dumps(data)[:2000]

    async def _step_build(self, goal: str, project_name: str) -> str:
        """Start a build job and poll until done (max 10 min)."""
        # Ensure project_name fits schema (max 80 chars, kebab-case)
        safe_project_name = re.sub(r'[^a-z0-9-]', '-', project_name.lower())[:80]
        # Ensure project_name meets min_length=1 constraint
        if not safe_project_name:
            safe_project_name = "prosper-project"
        # Schema requires goal max 4000 chars - truncate if needed
        safe_goal = goal[:4000] if len(goal) > 4000 else goal
        # Ensure goal meets min_length=10 constraint
        if len(safe_goal) < 10:
            safe_goal = safe_goal.ljust(10, '.')  # Pad with periods to reach 10 chars
        payload = {
            "goal": safe_goal,
            "project_name": safe_project_name,
            "run_install": True,
            "run_smoke": True,
            "max_iterations": 10,
            "allow_exec": True,
        }
        try:
            start = await self._post("/build/start", payload)
        except httpx.HTTPStatusError as e:
            # Log the full 422 response body for debugging
            error_body = e.response.text if e.response else "No response body"
            print(f"[INTENT_ROUTER] /build/start failed with {e.response.status_code}: {error_body}")
            print(f"[INTENT_ROUTER] Payload sent: {json.dumps(payload)}")
            raise
        job_id = start.get("job_id")
        if not job_id:
            return json.dumps(start)

        poll_url = f"/build/jobs/{job_id}"
        deadline = asyncio.get_event_loop().time() + 600
        while asyncio.get_event_loop().time() < deadline:
            await asyncio.sleep(8)
            async with httpx.AsyncClient(timeout=30) as client:
                resp = await client.get(
                    f"{self.base_url}{poll_url}",
                    headers=self._headers,
                )
                if resp.status_code != 200:
                    continue
                job = resp.json()
            status = job.get("status", "")
            if status in ("success", "failed", "cancelled"):
                return job.get("final_summary") or f"Build {status}: {job_id}"

        return f"Build job {job_id} still running (check /build/jobs/{job_id})"

    async def _step_write(self, goal: str, _project_name: str) -> str:
        data = await self._post("/chat", {"message": goal})
        if "response" in data:
            return data["response"]
        if "output" in data:
            return data["output"]
        raise ValueError(f"Unexpected response from /chat: missing 'response' and 'output' keys. Got: {json.dumps(data)[:200]}")

    async def _step_analyze(self, goal: str, _project_name: str) -> str:
        try:
            data = await self._post("/analyze", {"goal": goal, "depth": "deep"})
            return data.get("result") or data.get("response") or json.dumps(data)[:2000]
        except Exception:
            return await self._step_think(goal, _project_name)

    async def _step_remember(self, goal: str, _project_name: str) -> str:
        data = await self._post("/remember", {"query": goal, "tags": ["run-pipeline"]})
        return data.get("id") or "Stored to memory."

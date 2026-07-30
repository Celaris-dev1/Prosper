"""
Commandment 1 — /think (THINK)
Plan Mode: OODA Loop → Markdown Execution Plan
"""
import json
import uuid
from fastapi import APIRouter, Request
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from typing import Optional
from core.llm import llm_call, llm_stream

router = APIRouter()

THINK_SYSTEM = """You are Prosper's Pre-Frontal Cortex running PLAN MODE.

Your job: receive a goal and output a rigorous, Markdown-based Execution Plan.

OODA LOOP:
1. OBSERVE — Identify intent, constraints, unknowns, dependencies.
2. ORIENT  — Map against available resources and past knowledge.
3. DECIDE  — Choose the optimal execution path.
4. ACT     — Produce the plan and hand off first step.

PLAN FORMAT (strict Markdown):
```
## 🎯 GOAL
One-sentence definition of success.

## 📋 PHASES
### Phase 1: [Name]
**Steps:**
- [ ] Step 1.1 — [Action]
- [ ] Step 1.2 — [Action]
**Checkpoint:** [Criteria to confirm Phase 1 is complete]

### Phase 2: [Name]
...

## ⚡ FIRST ACTION
State exactly which endpoint handles the first step (/code, /search, /act, etc.)

## ⚠️ RISKS & UNKNOWNS
- Risk 1
- Risk 2

## 📊 ESTIMATED COMPLEXITY
[Low / Medium / High] — [Brief reason]
```

Be precise. Be sovereign. No filler."""


class ThinkRequest(BaseModel):
    goal: str
    constraints: Optional[list[str]] = []
    context: Optional[str] = None
    stream: Optional[bool] = False


class ThinkResponse(BaseModel):
    plan_id: str
    goal: str
    plan: str
    first_action: str
    complexity: str


@router.post("", summary="Initiate Plan Mode — OODA Loop → Execution Plan")
async def think(req: ThinkRequest, request: Request):
    """
    Breaks down any complex goal into a structured, phased Markdown plan.
    Stores the plan in Layer 1 (Sensory) memory for the session.
    """
    sensory = request.app.state.sensory

    constraints_text = "\n".join(f"- {c}" for c in req.constraints) if req.constraints else "None"
    context_text     = f"\n\n**Additional Context:**\n{req.context}" if req.context else ""

    prompt = f"""**GOAL:** {req.goal}

**CONSTRAINTS:**
{constraints_text}
{context_text}

Execute the OODA loop and produce the Execution Plan now."""

    if req.stream:
        async def stream_plan():
            full_plan = ""
            async for chunk in llm_stream(prompt, system=THINK_SYSTEM, context=sensory.get_conversation()):
                full_plan += chunk
            plan_id = str(uuid.uuid4())[:8]
            sensory.set_plan({"id": plan_id, "goal": req.goal, "plan": full_plan})
            sensory.append_message("user", f"/think: {req.goal}")
            sensory.append_message("assistant", full_plan)
            payload = {"response": full_plan, "plan_id": plan_id, "goal": req.goal, "status": "PLAN_READY"}
            yield f"data: {json.dumps(payload)}\n\n"
            yield "data: [DONE]\n\n"

        return StreamingResponse(stream_plan(), media_type="text/event-stream")

    # Non-streaming
    plan_id = str(uuid.uuid4())[:8]
    plan    = await llm_call(prompt, system=THINK_SYSTEM, mode="plan", context=sensory.get_conversation())

    # Store in sensory memory
    sensory.set_plan({"id": plan_id, "goal": req.goal, "plan": plan})
    sensory.append_message("user", f"/think: {req.goal}")
    sensory.append_message("assistant", plan)

    # Extract first action heuristic
    first_action = _extract_first_action(plan)
    complexity   = _extract_complexity(plan)

    return {
        "plan_id": plan_id,
        "goal": req.goal,
        "plan": plan,
        "first_action": first_action,
        "complexity": complexity,
        "status": "PLAN_READY",
    }


@router.get("/current", summary="Get the active plan from session memory")
async def get_current_plan(request: Request):
    plan = request.app.state.sensory.get_plan()
    if not plan:
        return {"status": "NO_ACTIVE_PLAN", "plan": None}
    return {"status": "ACTIVE", **plan}


def _extract_first_action(plan: str) -> str:
    for line in plan.split("\n"):
        if "FIRST ACTION" in line.upper() or "/code" in line or "/search" in line or "/act" in line:
            if any(ep in line for ep in ["/code", "/search", "/act", "/analyze", "/archive"]):
                return line.strip("- ").strip()
    return "Review plan and call appropriate endpoint"


def _extract_complexity(plan: str) -> str:
    lower = plan.lower()
    if "high" in lower and "complexity" in lower:
        return "High"
    elif "medium" in lower and "complexity" in lower:
        return "Medium"
    return "Low"

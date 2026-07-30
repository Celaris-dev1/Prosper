"""
Commandment 1 V2 — /think (ENHANCED)
Plan Mode with Self-Correction Loops: OODA + Verification
"""

import asyncio
import json
import uuid
from fastapi import APIRouter, Request
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from typing import Optional, List
from core.llm import llm_call, llm_stream

router = APIRouter()

THINK_SYSTEM = """You are Prosper's Pre-Frontal Cortex running PLAN MODE V2.

Your job: receive a goal and output a rigorous, Markdown-based Execution Plan with self-verification.

OODA LOOP WITH SELF-CORRECTION:
1. OBSERVE — Identify intent, constraints, unknowns, dependencies.
2. ORIENT  — Map against available resources and past knowledge.
3. DECIDE  — Choose the optimal execution path.
4. ACT     — Produce the plan and hand off first step.
5. VERIFY  — Check the plan for logical consistency and feasibility.
6. CORRECT — Identify gaps and refine the plan.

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
**Risks:** [Potential issues and mitigation]

### Phase 2: [Name]
...

## ⚡ FIRST ACTION
State exactly which endpoint handles the first step (/code, /search, /act, etc.)

## ⚠️ RISKS & UNKNOWNS
- Risk 1: [Impact] → [Mitigation]
- Risk 2: [Impact] → [Mitigation]

## 📊 ESTIMATED COMPLEXITY
[Low / Medium / High] — [Brief reason]

## ✅ VERIFICATION CHECKLIST
- [ ] All phases are logically connected
- [ ] No circular dependencies
- [ ] Resource requirements are realistic
- [ ] Timeline is achievable
- [ ] Success criteria are measurable
```

Be precise. Be sovereign. No filler. Include verification."""

class ThinkRequest(BaseModel):
    goal: str
    constraints: Optional[List[str]] = []
    context: Optional[str] = None
    stream: Optional[bool] = False
    verify: Optional[bool] = True  # Enable self-correction

class ThinkResponse(BaseModel):
    plan_id: str
    goal: str
    plan: str
    first_action: str
    complexity: str
    verification_passed: bool
    corrections: Optional[List[str]] = []

@router.post("", summary="Enhanced Plan Mode with Self-Correction")
async def think_v2(req: ThinkRequest, request: Request):
    """
    Generates a structured execution plan with built-in verification and self-correction.
    """
    sensory = request.app.state.sensory
    
    constraints_text = "\n".join(f"- {c}" for c in req.constraints) if req.constraints else "None"
    context_text = f"\n\n**Additional Context:**\n{req.context}" if req.context else ""
    
    prompt = f"""**GOAL:** {req.goal}

**CONSTRAINTS:**
{constraints_text}
{context_text}

Execute the OODA loop with self-verification and produce the Execution Plan now."""
    
    # Generate initial plan
    plan = await llm_call(
        prompt,
        system=THINK_SYSTEM,
        mode="plan",
        context=sensory.get_conversation(),
    )
    
    # Self-verification if enabled
    verification_passed = True
    corrections = []
    
    if req.verify:
        verification_prompt = f"""Review this execution plan and identify any issues:

{plan}

Check for:
1. Logical consistency (no circular dependencies)
2. Feasibility (resources and timeline)
3. Completeness (all necessary steps included)
4. Clarity (objectives are measurable)

If issues are found, list them. If the plan is solid, respond with "VERIFIED"."""
        
        verification_result = await llm_call(
            verification_prompt,
            system="You are a rigorous plan reviewer. Be critical and thorough.",
            mode="analyze",
        )
        
        if "VERIFIED" not in verification_result.upper():
            verification_passed = False
            corrections.append(verification_result)
            
            # Auto-correct the plan
            correction_prompt = f"""The following issues were found in this plan:

{verification_result}

Original plan:
{plan}

Generate an improved version that addresses all issues."""
            
            plan = await llm_call(
                correction_prompt,
                system=THINK_SYSTEM,
                mode="plan",
            )
    
    plan_id = str(uuid.uuid4())[:8]
    sensory.set_plan({"id": plan_id, "goal": req.goal, "plan": plan})
    sensory.append_message("user", f"/think: {req.goal}")
    sensory.append_message("assistant", plan)
    
    first_action = _extract_first_action(plan)
    complexity = _extract_complexity(plan)

    # Harvest this planning run as a reusable skill (background, non-blocking)
    try:
        from core.skill_harvester import maybe_harvest_skill
        _steps = ["OODA loop — Observe/Orient/Decide/Act", "Plan generation", "Verification pass"]
        if corrections:
            _steps.append("Self-correction applied")
        asyncio.create_task(maybe_harvest_skill(
            task_type="think",
            goal=req.goal,
            steps=_steps,
            result=plan[:400],
        ))
    except Exception:
        pass

    result = {
        "plan_id": plan_id,
        "goal": req.goal,
        "plan": plan,
        "first_action": first_action,
        "complexity": complexity,
        "verification_passed": verification_passed,
        "corrections": corrections,
        "status": "PLAN_READY" if verification_passed else "PLAN_REVISED",
    }

    if req.stream:
        async def stream_result():
            payload = {**result, "response": plan}
            yield f"data: {json.dumps(payload)}\n\n"
            yield "data: [DONE]\n\n"
        return StreamingResponse(stream_result(), media_type="text/event-stream")

    return result

def _extract_first_action(plan: str) -> str:
    for line in plan.split("\n"):
        if "FIRST ACTION" in line.upper() or "/code" in line or "/search" in line or "/act" in line:
            if any(ep in line for ep in ["/code", "/search", "/act", "/analyze", "/archive", "/scaffold"]):
                return line.strip("- ").strip()
    return "Review plan and call appropriate endpoint"

def _extract_complexity(plan: str) -> str:
    lower = plan.lower()
    if "high" in lower and "complexity" in lower:
        return "High"
    elif "medium" in lower and "complexity" in lower:
        return "Medium"
    return "Low"

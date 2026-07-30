"""
/skills — Skill Registry HTTP API
===================================
Expose the SkillRegistry over REST so the UI and operators can inspect,
search, add, rate, and prune skills.

Endpoints
---------
    GET    /skills                  list all skills (paginated)
    GET    /skills/stats            registry statistics
    GET    /skills/search           keyword search
    GET    /skills/{id}             get one skill
    POST   /skills                  manually add a skill
    POST   /skills/{id}/feedback    record a success or failure use
    DELETE /skills/{id}             delete a skill
"""
from __future__ import annotations

from typing import List, Optional

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field

from memory.skill import get_skill_registry

router = APIRouter()


# ── Schemas ────────────────────────────────────────────────────────

class SkillCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=80)
    description: str = Field(..., min_length=5, max_length=300)
    code_snippet: str = Field(..., min_length=1)
    language: str = Field("any", pattern=r"^(python|typescript|javascript|bash|gdscript|any)$")
    tags: List[str] = Field(default_factory=list)
    source: str = Field("manual")

class FeedbackRequest(BaseModel):
    success: bool


# ── Endpoints ──────────────────────────────────────────────────────

@router.get("", summary="List all skills")
async def list_skills(
    language: Optional[str] = Query(None),
    source:   Optional[str] = Query(None),
    limit:    int           = Query(100, ge=1, le=500),
):
    registry = get_skill_registry()
    skills = await registry.list_all(language=language, source=source, limit=limit)
    return {"total": len(skills), "skills": skills}


@router.get("/stats", summary="Registry statistics")
async def skill_stats():
    registry = get_skill_registry()
    return await registry.stats()


@router.get("/search", summary="Keyword search for relevant skills")
async def search_skills(
    q:        str           = Query(..., min_length=1),
    language: Optional[str] = Query(None),
    top_k:    int           = Query(10, ge=1, le=50),
):
    registry = get_skill_registry()
    results = await registry.search(q, language=language, top_k=top_k, min_score=0.01)
    return {"query": q, "count": len(results), "skills": results}


@router.get("/{skill_id}", summary="Get a skill by ID")
async def get_skill(skill_id: str):
    registry = get_skill_registry()
    skill = await registry.get(skill_id)
    if not skill:
        raise HTTPException(404, "Skill not found")
    return skill.to_dict()


@router.post("", summary="Manually add a skill", status_code=201)
async def create_skill(body: SkillCreate):
    registry = get_skill_registry()
    skill_id = await registry.add(
        name=body.name,
        description=body.description,
        code_snippet=body.code_snippet,
        language=body.language,
        tags=body.tags,
        source=body.source,
    )
    return {"skill_id": skill_id, "status": "created"}


@router.post("/{skill_id}/feedback", summary="Record success or failure for a skill")
async def skill_feedback(skill_id: str, body: FeedbackRequest):
    registry = get_skill_registry()
    ok = await registry.record_use(skill_id, success=body.success)
    if not ok:
        raise HTTPException(404, "Skill not found")
    return {"skill_id": skill_id, "success": body.success, "status": "recorded"}


@router.delete("/{skill_id}", summary="Delete a skill")
async def delete_skill(skill_id: str):
    registry = get_skill_registry()
    ok = await registry.delete(skill_id)
    if not ok:
        raise HTTPException(404, "Skill not found")
    return {"skill_id": skill_id, "status": "deleted"}

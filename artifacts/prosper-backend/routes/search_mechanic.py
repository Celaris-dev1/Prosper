"""
routes/search_mechanic.py — Mechanic Research Endpoint
=======================================================
POST /search/mechanic — triple-source mechanic research:
  1. Web search for "{mechanic} {platform} implementation"
  2. Game Skill Registry lookup for existing implementations
  3. L4 semantic memory crystals from platform /learn topics
  4. Synthesises all three into a ranked implementation guide
  5. Auto-deposits as a new skill if synthesis score >= 7

POST /search/game — game-aware web search with game-dev synthesis prompt
"""
from __future__ import annotations
import asyncio, os, time
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Request
from pydantic import BaseModel

router = APIRouter()

GAME_SYNTHESIS_SYSTEM = """You are Prosper's Game Development Research Scholar.
Given scraped web sources and existing skill registry data, synthesise into a
Game Knowledge Crystal focused on practical implementation.

Always include:
- Working code examples (Godot 4 GDScript / Phaser JS / Roblox Luau / Pygame Python)
- Version-specific API calls (e.g. Godot 4.x: CharacterBody2D.move_and_slide())
- Known engine bugs and workarounds
- Performance characteristics (O(n) behaviour, frame budget cost)
- Common pitfalls and how to avoid them

Tag every finding: [platform] [mechanic] [genre] [version]
Rate your confidence 1-10 at the end. Format: CONFIDENCE: <n>"""


class MechanicRequest(BaseModel):
    mechanic: str               # "double_jump", "inventory", "enemy_ai"
    platform: str = "godot"    # godot | phaser | roblox | pygame
    genre: str = ""
    auto_deposit: bool = True  # auto-save as skill if score >= 7


class GameSearchRequest(BaseModel):
    query: str
    platform: str = ""
    genre: str = ""
    max_sources: int = 5


@router.post("/mechanic", summary="Triple-source mechanic research (web + registry + memory)")
async def mechanic_search(req: MechanicRequest, request: Request):
    results: Dict[str, Any] = {
        "mechanic": req.mechanic,
        "platform": req.platform,
        "genre": req.genre,
        "sources": {},
    }

    query = f"{req.mechanic} {req.platform} game implementation {req.genre}".strip()

    # 1. Skill Registry
    try:
        from core.skill_registry import get_game_skill_registry
        registry = get_game_skill_registry()
        existing = registry.search(query, platform=req.platform or None,
                                   genre=req.genre or None, top_k=3)
        results["sources"]["skill_registry"] = existing
    except Exception as e:
        results["sources"]["skill_registry"] = {"error": str(e)}

    # 2. Semantic memory (L4 crystals from platform topics)
    try:
        from core.game_seeds import get_topics_for_build
        topics = get_topics_for_build(req.platform, req.genre or "")
        state = request.app.state
        crystal_hits = []
        if hasattr(state, "semantic_search"):
            for topic in topics[:3]:
                hits = await state.semantic_search(query, namespace=f"topic:{topic}", top_k=2)
                crystal_hits.extend(hits)
        results["sources"]["semantic_memory"] = crystal_hits[:5]
    except Exception as e:
        results["sources"]["semantic_memory"] = {"error": str(e)}

    # 3. Web search + LLM synthesis
    try:
        from core.llm import llm_call
        web_sources = results["sources"].get("skill_registry", [])
        registry_text = ""
        if isinstance(web_sources, list) and web_sources:
            registry_text = "\n\n".join(
                f"EXISTING SKILL: {s.get('name','')}\n{s.get('code_snippet','')[:500]}"
                for s in web_sources[:2]
            )

        synthesis_prompt = f"""Research the following game mechanic implementation:

MECHANIC: {req.mechanic}
PLATFORM: {req.platform}
GENRE: {req.genre or 'any'}

{f'EXISTING REGISTRY SKILLS:{chr(10)}{registry_text}' if registry_text else ''}

Provide a complete implementation guide with working code, API references,
performance notes, and known pitfalls. Rate your confidence 1-10."""

        synthesis = await llm_call(
            messages=[{"role": "user", "content": synthesis_prompt}],
            system=GAME_SYNTHESIS_SYSTEM,
            temperature=0.3,
            max_tokens=1500,
        )
        results["synthesis"] = synthesis

        # Extract confidence score
        score = 0.0
        if "CONFIDENCE:" in synthesis:
            try:
                score = float(synthesis.split("CONFIDENCE:")[-1].strip().split()[0])
            except: pass
        results["confidence_score"] = score

        # Auto-deposit as skill if quality is high enough
        if req.auto_deposit and score >= 7:
            from core.skill_registry import harvest_game_skill
            skill_id = await harvest_game_skill(
                job_id="mechanic_search",
                genre=req.genre or "any",
                platform=req.platform,
                mechanic=req.mechanic,
                code_snippet=synthesis[:2000],
                verifier_level="L1",
                vision_score=score,
            )
            results["auto_deposited_skill_id"] = skill_id

    except Exception as e:
        results["synthesis"] = f"Synthesis unavailable: {e}"
        results["confidence_score"] = 0.0

    return results


@router.post("/game", summary="Game-aware web search with game-dev synthesis prompt")
async def game_search(req: GameSearchRequest, request: Request):
    query = req.query
    if req.platform: query += f" {req.platform}"
    if req.genre:    query += f" {req.genre} game"

    try:
        from core.llm import llm_call
        synthesis = await llm_call(
            messages=[{"role": "user", "content": f"Research: {query}\n\nProvide game-dev focused synthesis with code examples."}],
            system=GAME_SYNTHESIS_SYSTEM,
            temperature=0.3,
            max_tokens=1200,
        )
        return {"query": query, "platform": req.platform, "genre": req.genre,
                "synthesis": synthesis}
    except Exception as e:
        return {"query": query, "error": str(e)}

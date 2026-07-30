"""
Memory Browser — Phase 8: Developer Ergonomics
===============================================
GET /memory/crystals            - paginated crystal list
GET /memory/crystals/{id}       - full crystal detail
GET /memory/crystals/{id}/related - nearest neighbours
GET /memory/graph/subgraph      - JSON subgraph for a named entity
GET /memory/contradictions      - unresolved contradiction pairs
POST /memory/contradictions/{id}/resolve - mark resolved
GET /memory/forget/stats        - eviction stats
POST /memory/crystals/{id}/pin  - pin a crystal
"""
from __future__ import annotations
from typing import Optional

from fastapi import APIRouter, HTTPException, Query, Request
from pydantic import BaseModel

router = APIRouter()


@router.get("/crystals", summary="Paginated crystal list with scores")
async def list_crystals(
    request: Request,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, le=100),
    min_quality: int = 0,
    tag: Optional[str] = None,
):
    working = request.app.state.working
    try:
        hooks = await working.list_crystal_hooks(limit=page_size * 10)
    except Exception:
        hooks = []

    if tag:
        hooks = [h for h in hooks if tag in (h.get("tags") or [])]
    if min_quality:
        hooks = [h for h in hooks if (h.get("quality_score") or 0) >= min_quality]

    start = (page - 1) * page_size
    page_data = hooks[start: start + page_size]

    return {
        "page":       page,
        "page_size":  page_size,
        "total":      len(hooks),
        "crystals":   page_data,
    }


@router.get("/crystals/{crystal_id}", summary="Full crystal detail")
async def get_crystal(crystal_id: str, request: Request):
    working = request.app.state.working
    try:
        hook = await working.get_crystal_hook(crystal_id)
    except Exception:
        hook = None
    if not hook:
        raise HTTPException(404, f"Crystal {crystal_id} not found")

    # Access log
    try:
        from memory import forget
        forget.record_access(crystal_id)
    except Exception:
        pass

    # Graph connections
    graph_connections = []
    try:
        graph = request.app.state.graph
        graph_connections = await graph.get_edges(crystal_id, hop_limit=1)
    except Exception:
        pass

    return {**hook, "graph_connections": graph_connections}


@router.get("/crystals/{crystal_id}/related", summary="Nearest-neighbour crystals by vector similarity")
async def related_crystals(crystal_id: str, request: Request, top_k: int = 10):
    working = request.app.state.working
    try:
        hook = await working.get_crystal_hook(crystal_id)
    except Exception:
        hook = None
    if not hook:
        raise HTTPException(404, f"Crystal {crystal_id} not found")

    query = hook.get("summary") or hook.get("title") or ""
    try:
        semantic = request.app.state.semantic
        results = await semantic.search_vectors(query, top_k=top_k + 1)
        results = [r for r in results if r.get("crystal_id") != crystal_id][:top_k]
    except Exception:
        results = []
    return {"crystal_id": crystal_id, "related": results}


@router.get("/graph/subgraph", summary="JSON subgraph for a named entity")
async def get_subgraph(request: Request, entity: str = Query(...)):
    try:
        graph = request.app.state.graph
        nodes, edges = await graph.subgraph(entity, hops=2)
        return {"entity": entity, "nodes": nodes, "edges": edges}
    except Exception as e:
        return {"entity": entity, "nodes": [], "edges": [], "error": str(e)}


@router.get("/contradictions", summary="Unresolved contradiction pairs")
async def list_contradictions():
    from memory import contradiction_resolver
    return {"contradictions": contradiction_resolver.list_unresolved()}


class ResolveBody(BaseModel):
    keep_crystal: Optional[str] = None


@router.post("/contradictions/{contradiction_id}/resolve", summary="Mark contradiction resolved")
async def resolve_contradiction(contradiction_id: int, body: ResolveBody):
    from memory import contradiction_resolver
    contradiction_resolver.resolve(contradiction_id, body.keep_crystal)
    return {"resolved": True, "id": contradiction_id}


@router.get("/forget/stats", summary="Crystal eviction stats")
async def forget_stats():
    from memory import forget
    return forget.stats()


@router.post("/crystals/{crystal_id}/pin", summary="Pin a crystal to prevent eviction")
async def pin_crystal(crystal_id: str):
    from memory import forget
    forget.pin(crystal_id)
    return {"pinned": True, "crystal_id": crystal_id}

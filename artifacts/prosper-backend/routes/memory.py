"""
Memory management — forget, flush, stats, inspect.
Operator-grade controls over the semantic + graph layers.
"""

from fastapi import APIRouter, Request, HTTPException
from pydantic import BaseModel
from typing import Optional
import uuid

from memory.retrieval import MemoryRetriever

router = APIRouter()


class ForgetRequest(BaseModel):
    crystal_id: str


@router.post("/forget", summary="Remove a crystal from semantic + graph + Redis hook")
async def forget(req: ForgetRequest, request: Request):
    semantic = request.app.state.semantic
    graph    = request.app.state.graph
    working  = request.app.state.working

    removed_chunks = await semantic.remove_crystal(req.crystal_id)
    removed_edges  = await graph.remove_by_crystal(req.crystal_id)

    try:
        await working.delete(f"crystal:hook:{req.crystal_id}")
        idx = await working.get("crystal:index") or []
        if req.crystal_id in idx:
            idx = [c for c in idx if c != req.crystal_id]
            await working.set("crystal:index", idx, ttl=90 * 24 * 60 * 60)
    except Exception as e:
        print(f"⚠️ Failed to clean Redis hook for {req.crystal_id}: {e}")

    if removed_chunks == 0 and removed_edges == 0:
        raise HTTPException(
            status_code=404,
            detail=f"Crystal {req.crystal_id} not found in any memory layer.",
        )

    return {
        "crystal_id":            req.crystal_id,
        "removed_vector_chunks": removed_chunks,
        "removed_graph_edges":   removed_edges,
        "status":                "FORGOTTEN",
    }


@router.post("/flush", summary="Force-flush semantic + graph stores to disk")
async def flush(request: Request):
    await request.app.state.semantic.flush()
    await request.app.state.graph.flush()
    return {"status": "FLUSHED"}


@router.get("/stats", summary="Stats for all five memory layers")
async def stats(request: Request):
    app = request.app
    return {
        "sensory":  app.state.sensory.stats(),
        "working":  app.state.working.stats(),
        "semantic": app.state.semantic.stats(),
        "graph":    app.state.graph.stats(),
        "deep":     app.state.deep.stats(),
    }


class StoreRequest(BaseModel):
    content: str
    type: str = "fact"
    topic: str = ""


@router.post("/store", summary="Store a new crystal in semantic memory")
async def store(req: StoreRequest, request: Request):
    semantic = request.app.state.semantic
    crystal_id = str(uuid.uuid4())
    title = req.topic if req.topic else "Unknown"
    try:
        await semantic.add_crystal(
            crystal_id=crystal_id,
            title=title,
            text=req.content,
            extra_meta={"type": req.type} if req.type else None,
            namespace=f"topic:{req.topic}" if req.topic else "",
        )

        # Check for contradictions with existing crystals
        from memory.contradiction_resolver import check_new_crystal
        contradictions = await check_new_crystal(crystal_id, req.content, semantic)
        if contradictions:
            print(f"⚠️  Crystal {crystal_id} contradicts {len(contradictions)} existing crystal(s)")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    return {"crystal_id": crystal_id, "status": "STORED"}


class InspectRequest(BaseModel):
    query: str
    candidate_pool: Optional[int] = 30
    use_graph: Optional[bool]     = True
    graph_depth: Optional[int]    = 1
    use_rerank: Optional[bool]    = True


@router.post("/inspect", summary="Show retrieval pipeline trace without LLM synthesis")
async def inspect(req: InspectRequest, request: Request):
    retriever = MemoryRetriever(
        request.app.state.semantic,
        request.app.state.graph,
        request.app.state.working,
    )
    return await retriever.retrieve(
        query          = req.query,
        top_k          = req.candidate_pool,
        candidate_pool = req.candidate_pool,
        use_graph      = req.use_graph,
        graph_depth    = req.graph_depth,
        use_rerank     = req.use_rerank,
        debug          = True,
    )


# ── GDD Memory Management (CC2-4) ────────────────────────────────────────

from typing import Optional
from pydantic import BaseModel


class GDDChunk(BaseModel):
    id: str
    content: str
    sequence: int
    section_name: Optional[str] = None
    token_count: int
    metadata: Optional[dict] = None


# NOTE: GDD listing is handled by routes/gdd_upload.py to avoid conflicts
# This endpoint is commented out to prevent route duplication with /memory/gdds in gdd_upload.py
# @router.get("/gdds", summary="List all GDDs stored in memory for the current user")
# async def list_gdds(request: Request):
#     """Returns list of all GDDs stored in memory. Used by Memory Library UI and Build from Memory dropdown."""
#     working = request.app.state.working
#     try:
#         # Get all GDD records from working memory
#         gdd_index = await working.get("gdd:index") or {}
#
#         gdds = []
#         for gdd_id, gdd_info in gdd_index.items():
#             gdds.append({
#                 "id": gdd_id,
#                 "name": gdd_info.get("name", "Unnamed GDD"),
#                 "upload_date": gdd_info.get("upload_date", "Unknown"),
#                 "chunk_count": gdd_info.get("chunk_count", 0),
#                 "total_tokens": gdd_info.get("total_tokens", 0),
#             })
#
#         return {"gdds": gdds, "count": len(gdds)}
#     except Exception as e:
#         raise HTTPException(status_code=500, detail=f"Failed to list GDDs: {str(e)}")


@router.get("/gdds/{gdd_id}", summary="Retrieve all chunks for a specific GDD from memory")
async def get_gdd_chunks(gdd_id: str, request: Request):
    """Retrieves all chunks for a specific GDD from memory and returns them in order.
    Used by CC1's analysis phase and conductor during build for context injection.
    Returns chunks in correct sequence with metadata."""
    working = request.app.state.working
    semantic = request.app.state.semantic

    try:
        # Get GDD index
        gdd_index = await working.get("gdd:index") or {}

        if gdd_id not in gdd_index:
            raise HTTPException(status_code=404, detail=f"GDD {gdd_id} not found")

        gdd_info = gdd_index[gdd_id]

        # Get all chunks for this GDD
        chunks = []
        sequence = 0

        # Try to get chunks from working memory first (stored as gdd:{gdd_id}:chunks)
        chunks_data = await working.get(f"gdd:{gdd_id}:chunks")
        if chunks_data:
            # Return chunks in sequence order
            for chunk_info in sorted(chunks_data, key=lambda x: x.get("sequence", 0)):
                chunks.append({
                    "id": chunk_info.get("id", ""),
                    "content": chunk_info.get("content", ""),
                    "sequence": chunk_info.get("sequence", 0),
                    "section_name": chunk_info.get("section_name"),
                    "token_count": chunk_info.get("token_count", 0),
                    "metadata": chunk_info.get("metadata", {}),
                })
        else:
            # Fallback: try to get from semantic memory by crystal ID pattern
            # This is for chunks stored via /learn endpoint
            try:
                all_crystals = await semantic.list_all_crystals()
                for crystal in all_crystals:
                    if crystal.get("namespace", "").startswith(f"gdd:{gdd_id}"):
                        crystal_data = await semantic.get_crystal(crystal["id"])
                        if crystal_data:
                            chunks.append({
                                "id": crystal["id"],
                                "content": crystal_data.get("text", ""),
                                "sequence": sequence,
                                "section_name": crystal.get("title"),
                                "token_count": len(crystal_data.get("text", "").split()),
                                "metadata": crystal.get("extra_meta", {}),
                            })
                            sequence += 1
            except Exception:
                pass

        return {
            "id": gdd_id,
            "name": gdd_info.get("name", "Unnamed GDD"),
            "upload_date": gdd_info.get("upload_date", "Unknown"),
            "chunk_count": len(chunks),
            "total_tokens": sum(c.get("token_count", 0) for c in chunks),
            "chunks": chunks,
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to retrieve GDD chunks: {str(e)}")


@router.delete("/gdds/{gdd_id}", summary="Delete a GDD from memory")
async def delete_gdd(gdd_id: str, request: Request):
    """Delete a GDD and all its chunks from memory."""
    working = request.app.state.working
    semantic = request.app.state.semantic

    try:
        # Get GDD index
        gdd_index = await working.get("gdd:index") or {}

        if gdd_id not in gdd_index:
            raise HTTPException(status_code=404, detail=f"GDD {gdd_id} not found")

        # Delete chunks from semantic memory
        try:
            all_crystals = await semantic.list_all_crystals()
            for crystal in all_crystals:
                if crystal.get("namespace", "").startswith(f"gdd:{gdd_id}"):
                    await semantic.remove_crystal(crystal["id"])
        except Exception:
            pass

        # Delete from working memory
        await working.delete(f"gdd:{gdd_id}:chunks")

        # Remove from index
        del gdd_index[gdd_id]
        await working.set("gdd:index", gdd_index)

        return {"status": "deleted", "gdd_id": gdd_id}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to delete GDD: {str(e)}")


# -- Crystals listing for Memory Library UI (B4.1) -----------------------------

@router.get("/crystals", summary="List all crystallized memory entries for UI display")
async def list_crystals(
    request: Request,
    page: int = 1,
    page_size: int = 50,
    tag: Optional[str] = None,
    topic: Optional[str] = None,
):
    """
    List all crystallized memory entries (crystals) for display in Memory Library UI.
    Returns topic, source, timestamp, and preview of crystallized content.
    Used by B4.1 - Memory Library UI visibility.
    """
    semantic = request.app.state.semantic

    try:
        # Get all crystals
        all_crystals = await semantic.list_all_crystals()

        # Filter by tag if provided
        if tag:
            all_crystals = [c for c in all_crystals if tag in (c.get("tags") or [])]

        # Filter by topic if provided
        if topic:
            all_crystals = [c for c in all_crystals
                          if (c.get("namespace", "").endswith(topic) or
                              c.get("topic") == topic or
                              topic in (c.get("tags") or []))]

        # Pagination
        start = (page - 1) * page_size
        end = start + page_size
        page_crystals = all_crystals[start:end]

        # Build result with full content for each crystal
        crystals = []
        for crystal in page_crystals:
            crystal_data = await semantic.get_crystal(crystal["id"])
            if crystal_data:
                crystals.append({
                    "id": crystal["id"],
                    "title": crystal.get("title", "Untitled"),
                    "topic": crystal.get("namespace", "").replace("topic:", ""),
                    "source_urls": crystal.get("source_urls", []),
                    "tags": crystal.get("tags", []),
                    "preview": crystal_data.get("text", "")[:500],  # First 500 chars
                    "full_content": crystal_data.get("text", ""),
                    "quality_score": crystal.get("quality_score", 0),
                    "created_at": crystal.get("created_at"),
                    "metadata": crystal.get("extra_meta", {}),
                    "memory_layer": "semantic",
                })

        return {
            "crystals": crystals,
            "page": page,
            "page_size": page_size,
            "total": len(all_crystals),
            "total_pages": (len(all_crystals) + page_size - 1) // page_size,
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to list crystals: {str(e)}")


@router.get("/crystals/{crystal_id}", summary="Get a single crystal with full content")
async def get_crystal(crystal_id: str, request: Request):
    """
    Get a single crystal by ID with full content for inspection.
    Used by Memory Library UI for click-through to full content.
    """
    semantic = request.app.state.semantic

    try:
        crystal_info = None
        all_crystals = await semantic.list_all_crystals()
        for c in all_crystals:
            if c["id"] == crystal_id:
                crystal_info = c
                break

        if not crystal_info:
            raise HTTPException(status_code=404, detail=f"Crystal {crystal_id} not found")

        crystal_data = await semantic.get_crystal(crystal_id)
        if not crystal_data:
            raise HTTPException(status_code=404, detail=f"Crystal {crystal_id} has no content")

        return {
            "id": crystal_id,
            "title": crystal_info.get("title", "Untitled"),
            "topic": crystal_info.get("namespace", "").replace("topic:", ""),
            "source_urls": crystal_info.get("source_urls", []),
            "tags": crystal_info.get("tags", []),
            "content": crystal_data.get("text", ""),
            "quality_score": crystal_info.get("quality_score", 0),
            "created_at": crystal_info.get("created_at"),
            "metadata": crystal_info.get("extra_meta", {}),
            "memory_layer": "semantic",
        }

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get crystal: {str(e)}")

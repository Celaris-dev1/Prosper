"""
Commandment 4 — /archive (ARCHIVE)
Memory: Compress session → Knowledge Crystal → Telegram (Layer 3) → Index in Redis (Layer 2)
"""
import uuid
import json
from datetime import datetime, timezone
from fastapi import APIRouter, Request, HTTPException
from pydantic import BaseModel
from typing import Optional
from core.llm import llm_call


def _utcnow_iso() -> str:
    return datetime.now(timezone.utc).isoformat()

router = APIRouter()

CRYSTAL_SYSTEM = """You are Prosper's Archivist. Your job is to generate a Knowledge Crystal:
a high-density, compressed summary of a research or work session.

Output strict Markdown:

## 🔮 KNOWLEDGE CRYSTAL
**ID:** {id}
**Created:** {timestamp}
**Topic:** [One-line topic]

## 📌 BLUF (Bottom Line Up Front)
[3-sentence executive summary]

## 🧠 KEY FACTS
- Fact 1
- Fact 2
- Fact 3

## 🔗 KEY SOURCES
- [Source 1](url)
- [Source 2](url)

## 💡 INSIGHTS
- Insight 1
- Insight 2

## 🏷️ SEARCH TAGS
[comma, separated, tags, for, retrieval]

## 🔍 SEARCH HOOK (100 words max)
[A dense paragraph that would allow future Prosper to find this crystal via keyword search]"""


class ArchiveRequest(BaseModel):
    title: Optional[str] = None
    tags: Optional[list[str]] = []
    custom_content: Optional[str] = None   # Override auto-generation


@router.post("", summary="Compress session into Knowledge Crystal → Telegram + Redis")
async def archive(req: ArchiveRequest, request: Request):
    """
    The Knowledge Crystal Protocol:
    1. Pull full session log from Layer 1
    2. LLM generates dense Markdown summary
    3. Compress to .gz and send to Telegram (Layer 3)
    4. Index Search Hook in Upstash (Layer 2)
    """
    sensory = request.app.state.sensory
    working = request.app.state.working
    deep    = request.app.state.deep

    crystal_id = str(uuid.uuid4())[:12]
    timestamp  = _utcnow_iso()

    # ── Step 1: Get session data ───────────────────────────
    snapshot = sensory.snapshot()
    if not snapshot["conversation"] and not req.custom_content:
        raise HTTPException(status_code=400, detail="No session data to archive. Have a conversation first.")

    # ── Step 2: Generate Crystal Summary ──────────────────
    if req.custom_content:
        crystal_markdown = req.custom_content
    else:
        convo_text = "\n".join(
            f"**{m['role'].upper()}:** {m['content']}"
            for m in snapshot["conversation"]
        )
        prompt = f"""Session to archive:

{convo_text}

Generate the Knowledge Crystal now. Use ID: {crystal_id}, Timestamp: {timestamp}"""

        crystal_markdown = await llm_call(
            prompt,
            system=CRYSTAL_SYSTEM,
            mode="research",
        )

    # ── Step 3: Build Crystal payload ─────────────────────
    crystal_payload = {
        "id": crystal_id,
        "title": req.title or f"Session {crystal_id}",
        "created_at": timestamp,
        "tags": req.tags,
        "summary_markdown": crystal_markdown,
        "raw_session": snapshot,
    }

    # ── Step 4: Send to Telegram (Layer 3) ────────────────
    try:
        # Note: We need the file_id for retrieval, so we'll store it in Layer 2
        # message_id is returned by send_crystal, but we also want the file_id
        # Let's modify send_crystal to return both
        message_id, file_id = await deep.send_crystal(
            crystal_id=crystal_id,
            content=crystal_payload,
            caption=f"🔮 *Knowledge Crystal* | `{crystal_id}` | {req.title or 'Session Archive'}",
        )
    except RuntimeError as e:
        raise HTTPException(status_code=503, detail=f"Telegram archive failed: {str(e)}")

    # ── Step 5: Index Search Hook in Redis (Layer 2) ──────
    search_hook = _extract_search_hook(crystal_markdown)
    hook_data = {
        "id": crystal_id,
        "title": req.title or f"Session {crystal_id}",
        "summary": search_hook,
        "telegram_message_id": message_id,
        "telegram_file_id": file_id,
        "created_at": timestamp,
        "tags": req.tags,
    }
    await working.store_crystal_hook(crystal_id, hook_data)

    # ── Step 6: Semantic Indexing (Local Vector Store) ────
    # We index the crystal in the local vector store for semantic retrieval.
    # The store will sentence-aware chunk the markdown and dedup by content hash.
    semantic_result = await request.app.state.semantic.add_crystal(
        crystal_id=crystal_id,
        title=req.title or f"Session {crystal_id}",
        text=crystal_markdown,
        extra_meta=hook_data
    )

    # ── Step 7: Extract and Index in Graph (Layer 4) ──────
    # Use LLM to extract entities and relationships from the crystal
    graph_extraction_prompt = f"""Extract key entities and their relationships from the following Knowledge Crystal. Focus on Subject-Predicate-Object triplets. For example: "Project X uses Technology Y", "Person A created Project B".

Knowledge Crystal:
{crystal_markdown}

Output a JSON array of objects, where each object has 'subject', 'predicate', 'object', and optionally 'metadata'.
Example: [
    {{"subject": "Project X", "predicate": "uses", "object": "Technology Y"}},
    {{"subject": "Person A", "predicate": "created", "object": "Project B", "metadata": {{"crystal_id": "{crystal_id}"}}}}
]
"""
    try:
        graph_triplets_raw = await llm_call(
            graph_extraction_prompt,
            system="You are a Knowledge Graph Extractor. Extract entities and relationships as JSON.",
            mode="research", # Use research mode for detailed extraction
            json_mode=True
        )
        graph_triplets = json.loads(graph_triplets_raw)
        for triplet in graph_triplets:
            await request.app.state.graph.add_triplet(
                subject=triplet["subject"],
                predicate=triplet["predicate"],
                obj=triplet["object"],
                metadata={**triplet.get("metadata", {}), "source_crystal_id": crystal_id}
            )
        sensory.append_message("system", f"[ARCHIVED] Crystal {crystal_id} indexed in Graph Memory.")
    except Exception as e:
        print(f"⚠️ Failed to extract or add to graph for crystal {crystal_id}: {e}")
        sensory.append_message("system", f"[ARCHIVED] Crystal {crystal_id} archived, but graph extraction failed: {e}")

    # ── Step 8: Log in sensory ────────────────────────────
    sensory.append_message("system", f"[ARCHIVED] Crystal {crystal_id} → Telegram msg {message_id}")

    return {
        "crystal_id": crystal_id,
        "telegram_message_id": message_id,
        "title": req.title or f"Session {crystal_id}",
        "tags": req.tags,
        "search_hook": search_hook[:200],
        "crystal_preview": crystal_markdown[:500],
        "semantic_indexing": semantic_result,
        "status": "ARCHIVED",
        "retrieve_with": f"POST /remember {{\"query\": \"{req.title or crystal_id}\"}}",
    }


@router.get("/list", summary="List all Knowledge Crystals from Redis index")
async def list_crystals(request: Request):
    working = request.app.state.working
    hooks   = await working.get_all_crystal_hooks()
    return {
        "count": len(hooks),
        "crystals": hooks,
    }


def _extract_search_hook(markdown: str) -> str:
    lines = markdown.split("\n")
    hook_lines = []
    in_hook = False
    for line in lines:
        if "SEARCH HOOK" in line.upper():
            in_hook = True
            continue
        if in_hook:
            if line.startswith("##"):
                break
            hook_lines.append(line)
    hook = " ".join(hook_lines).strip()
    if not hook:
        # Fallback: first 100 words of markdown
        words = " ".join(markdown.split()[:100])
        return words
    return hook

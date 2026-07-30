"""
Commandment 9 — /remember (REMEMBER)
Hybrid retrieval (BM25 + Vector + RRF + Reranker + GraphRAG) → LLM synthesis.

Upgrade T2-E: Retrieval Failure → Auto-Learn Trigger.

  After synthesis, retrieval_confidence is computed from crystal count and
  average rerank scores. When confidence falls below AUTO_LEARN_THRESHOLD,
  the query is automatically enqueued as a high-priority learn topic so
  Prosper goes out and researches what it doesn't know.

  The confidence score and any auto-learn trigger are surfaced in the
  response payload for transparency.
"""

import uuid
from fastapi import APIRouter, Request
from pydantic import BaseModel
from typing import Optional

from core.llm import llm_call
from memory.retrieval import MemoryRetriever

import os
AUTO_LEARN_THRESHOLD = float(os.getenv("PROSPER_AUTO_LEARN_THRESHOLD", "0.35"))

router = APIRouter()

REMEMBER_SYSTEM = """You are Prosper's Memory Retrieval Engine.

You have retrieved one or more Knowledge Crystals from the deep archive,
plus related concepts from the knowledge graph. Synthesize the most relevant
information for the current query.

Output:
## 🧠 RETRIEVED KNOWLEDGE
**Query:** {query}
**Crystals Found:** {count}

## 📌 RELEVANT FINDINGS
[Extract the most relevant parts from the crystals for this query]

## 🔗 SYNTHESIS
[How this retrieved knowledge applies to the current task, including any
related concepts surfaced from the knowledge graph]

## 📁 CRYSTAL REFERENCES
- Crystal ID: [id] | Created: [date] | Topic: [topic]"""


class RememberRequest(BaseModel):
    query: str
    depth: Optional[str]          = "Working"   # Working = chunks, Deep = pull full from Telegram
    max_crystals: Optional[int]   = 5
    candidate_pool: Optional[int] = 30
    synthesize: Optional[bool]    = True
    use_graph: Optional[bool]     = True
    graph_depth: Optional[int]    = 1
    use_rerank: Optional[bool]    = True
    debug: Optional[bool]         = False
    # T2-E: set to False to suppress auto-learn even on low confidence
    auto_learn: Optional[bool]    = True


@router.post("", summary="Hybrid retrieval (vector + BM25 + graph) → LLM synthesis")
async def remember(req: RememberRequest, request: Request):
    sensory  = request.app.state.sensory
    deep     = request.app.state.deep
    semantic = request.app.state.semantic
    graph    = request.app.state.graph
    working  = request.app.state.working

    task_id = str(uuid.uuid4())[:8]

    try:
        retriever = MemoryRetriever(semantic, graph, working)
        pipeline  = await retriever.retrieve(
            query          = req.query,
            top_k          = req.max_crystals,
            candidate_pool = req.candidate_pool,
            use_graph      = req.use_graph,
            graph_depth    = req.graph_depth,
            use_rerank     = req.use_rerank,
            debug          = req.debug,
        )

        crystals             = pipeline["crystals"]
        retrieval_confidence = pipeline.get("retrieval_confidence", 0.0)
    except Exception as e:
        # Log any unexpected errors
        print(f"[REMEMBER] Unexpected error: {e}")
        raise

    # ── T2-E: Auto-learn on knowledge gap ─────────────────────────
    auto_learn_triggered = False
    if not crystals:
        auto_learn_triggered = await _maybe_trigger_learn(
            request, req.query, confidence=0.0, enabled=req.auto_learn
        )
        return {
            "task_id":               task_id,
            "query":                 req.query,
            "crystals_found":        0,
            "retrieval_confidence":  0.0,
            "auto_learn_triggered":  auto_learn_triggered,
            "message": (
                "No matching Knowledge Crystals found. "
                + ("Auto-learn triggered — Prosper will research this topic."
                   if auto_learn_triggered
                   else "Try /learn to research this topic first.")
            ),
            "status": "NO_RESULTS",
            "debug":  pipeline.get("debug"),
        }

    if retrieval_confidence < AUTO_LEARN_THRESHOLD:
        auto_learn_triggered = await _maybe_trigger_learn(
            request, req.query, confidence=retrieval_confidence, enabled=req.auto_learn
        )

    # ── Deep retrieval from Telegram (Layer 3) ─────────────────────
    if req.depth == "Deep":
        for c in crystals:
            file_id = c.get("telegram_file_id")
            if not file_id:
                c["source"] = "vector_chunk_only"
                continue
            try:
                fetched = await deep.fetch_crystal_by_file_id(file_id)
                c["full_content"] = fetched.get("summary_markdown", "")
                c["source"] = "telegram_deep"
            except Exception as e:
                c["fetch_error"] = str(e)
                c["source"] = "vector_chunk_only"
    else:
        for c in crystals:
            c["source"] = "vector_chunk"

    for c in crystals:
        sensory.set(f"retrieved_crystal_{c['id']}", c)

    # ── LLM synthesis ──────────────────────────────────────────────
    synthesis = None
    if req.synthesize:
        crystals_text = "\n\n---\n\n".join(
            f"**Crystal {i+1}:** {c['title']}\n"
            f"**Created:** {c.get('created_at', 'Unknown')}\n"
            f"**Content:** {c.get('full_content', c.get('summary', ''))}"
            for i, c in enumerate(crystals)
        )

        graph_context_text = ""
        if pipeline.get("graph_expansion"):
            graph_context_text = "\n\n---\n\n**Related Concepts from Knowledge Graph:**\n"
            for entity in pipeline["graph_expansion"][:25]:
                graph_context_text += (
                    f"- {entity['source']} --({entity['relationship']})--> "
                    f"{entity['target']}\n"
                )

        prompt = (
            f"**Query:** {req.query}\n\n"
            f"**Retrieved Knowledge Crystals:**\n{crystals_text}"
            f"{graph_context_text}\n\n"
            "Synthesize the retrieved knowledge now. "
            "Incorporate insights from the knowledge graph if relevant."
        )

        synthesis = await llm_call(
            prompt,
            system  = REMEMBER_SYSTEM,
            mode    = "research",
            context = sensory.get_conversation(5),
        )

        sensory.append_message("user", f"/remember: {req.query}")
        sensory.append_message("assistant", synthesis)

    response = {
        "task_id":               task_id,
        "query":                 req.query,
        "depth":                 req.depth,
        "crystals_found":        len(crystals),
        "crystals":              crystals,
        "graph_expansion":       pipeline.get("graph_expansion", [])[:25],
        "synthesis":             synthesis,
        "retrieval_confidence":  retrieval_confidence,
        "auto_learn_triggered":  auto_learn_triggered,
        "status":                "RETRIEVED",
        "loaded_to":             "Layer 1 (RAM) — active for this session",
    }
    if req.debug:
        response["debug"] = pipeline.get("debug")
    return response


async def _maybe_trigger_learn(
    request: Request,
    query: str,
    confidence: float,
    enabled: bool,
) -> bool:
    """
    T2-E: Enqueue a high-priority learn task when retrieval confidence is low.

    Looks for a scheduler on app.state (LearnScheduler). If found, adds the
    query as an urgent research topic. Silently skips if no scheduler exists
    (e.g. during tests or if scheduler is disabled).

    Returns True if the learn task was successfully enqueued.
    """
    if not enabled:
        return False

    scheduler = getattr(request.app.state, "scheduler", None)
    if scheduler is None:
        return False

    topic = f"Research: {query}"
    try:
        if hasattr(scheduler, "add_topic"):
            await scheduler.add_topic(
                topic=topic,
                priority=9,
                tags=["auto_learn", "knowledge_gap"],
                due_in_minutes=3,
                meta={
                    "triggered_by":    "low_retrieval_confidence",
                    "confidence_score": confidence,
                    "original_query":   query,
                },
            )
        else:
            # Fallback: simple schedule add without priority support
            scheduler.schedule_topic(topic)
        print(
            f"🔁 Auto-learn triggered for query '{query}' "
            f"(confidence={confidence:.2f} < {AUTO_LEARN_THRESHOLD})"
        )
        return True
    except Exception as e:
        print(f"⚠️ Auto-learn enqueue failed: {e}")
        return False

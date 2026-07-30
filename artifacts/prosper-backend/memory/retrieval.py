"""
Prosper Unified Retrieval Pipeline — V29 (3.25 upgrade)
=========================================================
Builds on V28 (temporal ranking, access logging, contradiction filter).

V29 changes:
  - Namespace routing: if query_namespace is set, vector+BM25 search
    is scoped to that namespace first; falls back to global if not enough results
  - Graph expansion confidence weight improved: graph-expanded crystals
    penalised by (1 - 0.3 * hop_depth) for a smoother decay curve
  - Retrieval confidence formula updated to weight rerank_score over fused_score
  - debug output includes namespace info and confidence breakdown
"""
import asyncio
from typing import Any, Optional

from core.embeddings import arerank
from memory.hybrid import reciprocal_rank_fusion
from memory.temporal_ranker import rerank as temporal_rerank

import os
GRAPH_HOP_DECAY = float(os.getenv("PROSPER_GRAPH_HOP_DECAY", "0.65"))


async def _find_entities(graph, query: str, limit: int) -> list[str]:
    if hasattr(graph, "find_entities_semantic"):
        try:
            return await graph.find_entities_semantic(query, limit=limit)
        except Exception as e:
            print(f"⚠️ Semantic entity search failed, using substring fallback: {e}")
    return graph.find_entities(query, limit=limit)


class MemoryRetriever:
    def __init__(self, semantic, graph, working):
        self.semantic = semantic
        self.graph    = graph
        self.working  = working

    async def retrieve(
        self,
        query: str,
        top_k: int = 5,
        candidate_pool: int = 30,
        use_graph: bool = True,
        graph_depth: int = 1,
        use_rerank: bool = True,
        filter_contradicted: bool = False,
        namespace: str = "",
        debug: bool = False,
    ) -> dict[str, Any]:
        # ── Step 1: parallel candidate generation ─────────────────────────────
        # Namespace-scoped first; fall back to global if insufficient results
        ns_to_search = namespace

        vector_hits, bm25_hits = await asyncio.gather(
            self.semantic.search_vectors(query, top_k=candidate_pool, namespace=ns_to_search),
            asyncio.to_thread(self.semantic.search_bm25, query, candidate_pool, ns_to_search),
        )

        # Fallback to global if namespace search returned too few
        if ns_to_search and len(vector_hits) < max(3, top_k):
            global_v, global_b = await asyncio.gather(
                self.semantic.search_vectors(query, top_k=candidate_pool),
                asyncio.to_thread(self.semantic.search_bm25, query, candidate_pool),
            )
            # Merge, giving preference to namespace results
            seen_ids = {h["faiss_id"] for h in vector_hits}
            vector_hits += [h for h in global_v if h["faiss_id"] not in seen_ids]
            seen_ids_b = {h["faiss_id"] for h in bm25_hits}
            bm25_hits  += [h for h in global_b if h["faiss_id"] not in seen_ids_b]

        # ── Step 2: RRF fusion ─────────────────────────────────────────────────
        vec_ids = [str(h["faiss_id"]) for h in vector_hits]
        bm_ids  = [str(h["faiss_id"]) for h in bm25_hits]
        fused   = reciprocal_rank_fusion([vec_ids, bm_ids], top_k=candidate_pool)

        by_id: dict[str, dict] = {}
        for h in vector_hits:
            by_id[str(h["faiss_id"])] = dict(h)
        for h in bm25_hits:
            existing = by_id.get(str(h["faiss_id"]))
            if existing:
                existing["bm25_score"] = h.get("bm25_score")
            else:
                by_id[str(h["faiss_id"])] = dict(h)

        candidates: list[dict] = []
        for fid, fused_score in fused:
            chunk = by_id.get(fid)
            if not chunk:
                continue
            candidates.append({**chunk, "fused_score": fused_score})

        # ── Step 3: cross-encoder rerank ───────────────────────────────────────
        rerank_used = False
        if use_rerank and candidates:
            try:
                scores = await arerank(query, [c["text"] for c in candidates])
                for c, s in zip(candidates, scores):
                    c["rerank_score"] = s
                candidates.sort(key=lambda x: x.get("rerank_score", 0.0), reverse=True)
                rerank_used = True
            except Exception as e:
                print(f"⚠️ Rerank failed, falling back to fused score: {e}")
                candidates.sort(key=lambda x: x.get("fused_score", 0.0), reverse=True)
        else:
            candidates.sort(key=lambda x: x.get("fused_score", 0.0), reverse=True)

        # ── Step 4: dedup to crystal granularity ──────────────────────────────
        crystal_best: dict[str, dict] = {}
        for c in candidates:
            cid   = c["crystal_id"]
            score = c.get("rerank_score") or c.get("fused_score", 0.0)
            best  = crystal_best.get(cid)
            if not best or score > best.get("_score", 0.0):
                crystal_best[cid] = {**c, "_score": score}

        # ── Step 5: GraphRAG expansion ─────────────────────────────────────────
        graph_expansion: list[dict] = []
        graph_seeds: list[str]      = []
        if use_graph and graph_depth > 0:
            seeds: set[str] = set()
            for entity in await _find_entities(self.graph, query, limit=5):
                seeds.add(entity)
            for c in list(crystal_best.values())[:top_k]:
                title = c.get("title") or ""
                for entity in await _find_entities(self.graph, title, limit=3):
                    seeds.add(entity)
            graph_seeds = list(seeds)

            seed_crystal_scores   = {cid: d["_score"] for cid, d in crystal_best.items()}
            expansion_cid_depth: dict[str, int] = {}

            for entity in graph_seeds:
                for hop in range(1, graph_depth + 1):
                    related = await self.graph.get_related(entity, depth=hop)
                    graph_expansion.extend(related)
                    for triplet in related:
                        src_cid = triplet.get("metadata", {}).get("source_crystal_id")
                        if src_cid and src_cid not in crystal_best:
                            prev = expansion_cid_depth.get(src_cid)
                            if prev is None or hop < prev:
                                expansion_cid_depth[src_cid] = hop
                        for endpoint in (triplet["source"], triplet["target"]):
                            for cid in self.graph.crystals_for_entity(endpoint):
                                if cid not in crystal_best:
                                    prev = expansion_cid_depth.get(cid)
                                    if prev is None or hop < prev:
                                        expansion_cid_depth[cid] = hop

            if expansion_cid_depth:
                best_seed_score = max(seed_crystal_scores.values(), default=0.5)
                for cid, hop_depth in expansion_cid_depth.items():
                    if cid in crystal_best:
                        continue
                    chunks = self.semantic.get_chunks_for_crystal(cid)
                    if not chunks:
                        continue
                    chunk      = chunks[0]
                    graph_score = best_seed_score * (GRAPH_HOP_DECAY ** hop_depth)
                    crystal_best[cid] = {
                        **chunk,
                        "_score":    graph_score,
                        "via_graph": True,
                        "graph_hop": hop_depth,
                    }

        ranked = sorted(crystal_best.values(), key=lambda x: x["_score"], reverse=True)

        # ── Step 6: Temporal reranking ──────────────────────────────────────────
        for c in ranked:
            c["score"] = c["_score"]
        ranked = temporal_rerank(ranked)
        for c in ranked:
            c["_score"] = c.get("temporal_score", c["_score"])

        top_crystals = ranked[:top_k]

        # ── Step 7: Filter contradicted crystals ───────────────────────────────
        if filter_contradicted:
            try:
                from memory.contradiction_resolver import list_unresolved
                bad_ids = set()
                for cr in list_unresolved():
                    bad_ids.add(cr["crystal_a"])
                    bad_ids.add(cr["crystal_b"])
                top_crystals = [c for c in top_crystals if c.get("crystal_id") not in bad_ids]
            except Exception:
                pass

        # ── Step 8: Access logging ──────────────────────────────────────────────
        try:
            from memory.forget import record_access
            for c in top_crystals:
                cid = c.get("crystal_id")
                if cid:
                    record_access(cid)
        except Exception:
            pass

        # ── Step 9: Retrieval confidence ────────────────────────────────────────
        retrieval_confidence = _compute_confidence(top_crystals, rerank_used=rerank_used)

        result: dict[str, Any] = {
            "query":                query,
            "crystals":             [_to_crystal_view(c) for c in top_crystals],
            "graph_expansion":      graph_expansion,
            "graph_seeds":          graph_seeds,
            "retrieval_confidence": retrieval_confidence,
            "namespace":            namespace or None,
        }
        if debug:
            result["debug"] = {
                "vector_hits":      len(vector_hits),
                "bm25_hits":        len(bm25_hits),
                "fused_candidates": len(candidates),
                "rerank_used":      rerank_used,
                "graph_seeds":      graph_seeds,
                "namespace_filter": namespace or None,
                "confidence_breakdown": {
                    "top_scores":    [round(c.get("_score", 0.0), 3) for c in top_crystals[:5]],
                    "via_graph":     sum(1 for c in top_crystals if c.get("via_graph")),
                },
            }
        return result


def _compute_confidence(
    crystals: list[dict],
    rerank_used: bool = False,
) -> float:
    if not crystals:
        return 0.0
    # Use rerank_score if available (more reliable), else fused score
    scores = []
    for c in crystals:
        base = c.get("rerank_score") if rerank_used and c.get("rerank_score") else c.get("_score", 0.0)
        # Graph-expanded crystals are less directly relevant
        if c.get("via_graph"):
            hop = c.get("graph_hop", 1)
            base *= max(0.4, 1.0 - 0.3 * hop)
        scores.append(base)
    avg_score    = sum(scores) / len(scores)
    count_factor = min(len(crystals) / 3, 1.0)
    return round(min(avg_score * count_factor, 1.0), 3)


def _to_crystal_view(chunk: dict) -> dict:
    return {
        "id":               chunk["crystal_id"],
        "title":            chunk.get("title", ""),
        "summary":          chunk.get("text", "")[:400],
        "created_at":       chunk.get("created_at"),
        "tags":             chunk.get("tags", []),
        "telegram_file_id": chunk.get("telegram_file_id"),
        "stale":            chunk.get("stale", False),
        "freshness_score":  chunk.get("freshness_score"),
        "namespace":        chunk.get("namespace", ""),
        "scores": {
            "vector":    chunk.get("vector_score"),
            "bm25":      chunk.get("bm25_score"),
            "fused":     chunk.get("fused_score"),
            "rerank":    chunk.get("rerank_score"),
            "temporal":  chunk.get("temporal_score"),
            "via_graph": chunk.get("via_graph", False),
            "graph_hop": chunk.get("graph_hop"),
        },
    }

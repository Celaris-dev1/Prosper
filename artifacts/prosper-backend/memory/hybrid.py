"""
Hybrid Retrieval Helpers V28 — BM25 + RRF
==========================================
V28 change: BM25Index.add() also updates the crystal access log so that
BM25 index rebuilds count as a soft access signal.
"""
from __future__ import annotations

try:
    from rank_bm25 import BM25Okapi
except ImportError:
    BM25Okapi = None


MAX_BM25_DOCS = 2000  # Hard cap to prevent unbounded memory growth

class BM25Index:
    """In-memory BM25 over a tokenised corpus, lazily rebuilt when dirty."""

    def __init__(self):
        self._docs:  list[list[str]] = []
        self._ids:   list[str]       = []
        self._bm25   = None
        self._dirty  = False

    def add(self, doc_id: str, tokens: list[str]) -> None:
        if not tokens:
            return
        self._ids.append(doc_id)
        self._docs.append(tokens)
        self._dirty = True
        # V28: register in forget access log if this is a crystal id
        try:
            from memory.forget import register as forget_register
            forget_register(doc_id, quality_score=50.0)
        except Exception:
            pass

    def remove(self, doc_ids: set[str]) -> None:
        kept = [(i, t) for i, t in zip(self._ids, self._docs) if i not in doc_ids]
        self._ids  = [i for i, _ in kept]
        self._docs = [t for _, t in kept]
        self._dirty = True

    def _ensure(self):
        if BM25Okapi is None or not self._docs:
            self._bm25 = None
            return None
        if self._dirty or self._bm25 is None:
            self._bm25 = BM25Okapi(self._docs)
            self._dirty = False
        return self._bm25

    def search(self, query_tokens: list[str], top_k: int = 20) -> list[tuple[str, float]]:
        bm = self._ensure()
        if bm is None or not query_tokens:
            return []
        scores = bm.get_scores(query_tokens)
        ranked = sorted(zip(self._ids, scores), key=lambda x: x[1], reverse=True)
        return [(i, float(s)) for i, s in ranked[:top_k] if s > 0]

    @property
    def size(self) -> int:
        return len(self._ids)


def reciprocal_rank_fusion(
    rankings: list[list[str]],
    k: int = 60,
    top_k: int = 20,
) -> list[tuple[str, float]]:
    """Fuse multiple ranked id lists into a single ranking (RRF)."""
    scores: dict[str, float] = {}
    for ranking in rankings:
        for rank, doc_id in enumerate(ranking):
            scores[doc_id] = scores.get(doc_id, 0.0) + 1.0 / (k + rank + 1)
    return sorted(scores.items(), key=lambda x: x[1], reverse=True)[:top_k]

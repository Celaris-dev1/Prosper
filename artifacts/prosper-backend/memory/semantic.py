"""
SemanticMemory — keyword-compatible facade over the real vector store.

FIX (2026-08-13): This class previously had its OWN shallow SQLite table
(data/semantic_memory.db, which was effectively empty/0-byte) and only a
naive keyword `.search()`. That meant:
  * the crystallizer's `semantic.add_crystal(...)` hit AttributeError →
    /learn wrote NOTHING (flush/read-back failed) even though the agent
    crawled fine;
  * MemoryRetriever.retrieve()'s `semantic.search_vectors/search_bm25` hit
    AttributeError → the read path was dead even if crystals existed.

So `SemanticMemory` is now a thin adapter over `LocalVectorStore` (the real
FAISS + BM25 store at data/memory/prosper_index.faiss + prosper_metadata.json):
it inherits add_crystal/search_vectors/search_bm25/get_chunks_for_crystal,
and preserves the legacy `.search(topic)` / `.flush()` / `.count()` /
`get_entries_by_topic` / `read_back_check` API that routes/learn.py,
core/search_planner.py, core/mmo_backend_generator.py and routes/memory.py
rely on. All writes land in the FAISS store, so /learn and the retriever
finally share one real store.
"""
from __future__ import annotations

import uuid
from typing import Any, Dict, List, Optional

from memory.vector_store import LocalVectorStore


class SemanticMemory(LocalVectorStore):
    """
    Keyword-compatible facade over LocalVectorStore (FAISS + BM25 + metadata).

    Inherits:
      add_crystal, search_vectors, search_bm25, get_chunks_for_crystal,
      flush (async, persists FAISS+metadata), _persist, remove_crystal,
      record_access, stats, get_namespace_stats, get_dormant_crystals.
    """

    def __init__(self, db_path: Optional[str] = None):
        # db_path is accepted for backward compat but IGNORED: the real store
        # lives in data/memory/ (MEMORY_DIR) as LocalVectorStore defines it.
        super().__init__()

    # ── Legacy keyword API (kept for routes that call semantic.search) ─────
    async def search(self, query: str, top_k: int = 5) -> List[Dict[str, Any]]:
        """
        Keyword-oriented search over the vector store's chunks. Returns the
        classic shape callers expect: list of dicts with 'text', 'meta', etc.
        (Uses chunks from the real store, so /learn crystals ARE visible here.)
        """
        hits = self.search_bm25(query, top_k=top_k * 3)
        # Also throw in vector hits if BM25 found nothing meaningful.
        if len(hits) < 1:
            try:
                v = await self.search_vectors(query, top_k=top_k)
                hits = v or hits
            except Exception:
                pass
        out: List[Dict[str, Any]] = []
        for h in hits[:top_k]:
            meta = dict(h.get("extra_meta") or {})
            meta.setdefault("topic", (h.get("tags") or [None])[0] if h.get("tags") else None)
            out.append({
                "text": h.get("text") or h.get("summary") or "",
                "meta": meta,
                "topic": meta.get("topic"),
                "faiss_id": h.get("faiss_id"),
                "crystal_id": h.get("crystal_id"),
                "score": h.get("bm25_score") or h.get("vector_score"),
            })
        return out

    async def add(self, text: str, metadata: Optional[Dict[str, Any]] = None) -> None:
        """Add a plain text entry (legacy shim) by deferring to add_crystal."""
        meta = metadata or {}
        await self.add_crystal(
            crystal_id=uuid.uuid4().hex[:12],
            title=meta.get("title") or text[:60],
            text=text,
            extra_meta=dict(meta),
            namespace=meta.get("namespace", ""),
        )

    def count(self) -> int:
        """Number of stored chunks."""
        return len(self.metadata)

    async def flush(self) -> None:
        # LocalVectorStore already has an async flush() that persists FAISS+metadata.
        # Keep the override so no caller breaks if it awaited SemanticMemory.flush.
        await super().flush()

    async def read_back_check(self, topic: str) -> bool:
        """Confirm a crystal tagged for `topic` is persisted in the store."""
        needle = f"topic:{topic}"
        for c in self.metadata:
            tags = c.get("tags") or []
            if needle in tags or topic in tags or topic in (c.get("title") or "").lower():
                return True
        return False

    def get_all_entries(self) -> List[Dict[str, Any]]:
        return [dict(c) for c in self.metadata]

    def get_entries_by_topic(self, topic: str) -> List[Dict[str, Any]]:
        return [
            dict(c) for c in self.metadata
            if topic in (c.get("tags") or []) or topic in (c.get("title") or "").lower()
        ]

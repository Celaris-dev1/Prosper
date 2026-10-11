"""
Prosper Local Vector Store — v4 (3.25 upgrade)

HNSW-backed semantic memory with hybrid BM25 retrieval, content-hash dedup,
sentence-aware chunking, incremental persistence, async I/O, and graceful
migration from v3.

3.25 upgrades (store version 4):
  - HNSW parameters upgraded:
      M=64           (was 32)  — denser graph, better recall at scale
      efConstruction=200       (was 80)  — higher quality index build
      efSearch=128             (was 64)  — better search accuracy
  - Namespace support: crystals can be tagged with a topic namespace
    (e.g. "game:roblox", "code:python") for domain-routed retrieval
  - search_vectors() accepts optional namespace filter
  - get_namespace_stats() returns per-namespace crystal counts
  - Tunable dormancy window via PROSPER_DORMANT_DAYS (was hardcoded)

V3 features retained:
  T2-A: Semantic cross-crystal deduplication (cosine > 0.88)
  T2-B: Access counting and freshness decay
"""

import os
from core.paths import DATA_ROOT
import json
import hashlib
import asyncio
from datetime import datetime, timezone
from typing import Optional

try:
    import faiss
    import numpy as np
    _HAS_FAISS = True
except ImportError:
    _HAS_FAISS = False
    import numpy as np

from core.embeddings import EMBED_DIM, aembed_batch, embedding_backend as _embedding_backend
from core.chunker import chunk_text, tokenize
from memory.hybrid import BM25Index

MEMORY_DIR    = os.getenv("PROSPER_MEMORY_DIR", f"{DATA_ROOT}/memory")
INDEX_PATH    = os.path.join(MEMORY_DIR, "prosper_index.faiss")
METADATA_PATH = os.path.join(MEMORY_DIR, "prosper_metadata.json")

FLUSH_DEBOUNCE_S  = 5.0
FLUSH_MAX_DIRTY   = 25
HNSW_M            = 64     # upgraded from 32
EF_CONSTRUCTION   = 200    # upgraded from 80
EF_SEARCH         = 128    # upgraded from 64
STORE_VERSION     = 4

DEDUP_THRESHOLD      = float(os.getenv("PROSPER_DEDUP_THRESHOLD",   "0.88"))
DORMANT_DAYS_DEFAULT = int(os.getenv("PROSPER_DORMANT_DAYS",        "90"))


def _utcnow_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _cosine_np(a: np.ndarray, b: np.ndarray) -> float:
    na = np.linalg.norm(a)
    nb = np.linalg.norm(b)
    if na == 0.0 or nb == 0.0:
        return 0.0
    return float(np.dot(a, b) / (na * nb))


class LocalVectorStore:
    """
    HNSW vector index with id-mapped, chunked storage, semantic dedup (T2-A),
    access-count tracking (T2-B), and namespace routing (v4).
    """

    def __init__(self, dimension: int = EMBED_DIM):
        self.dimension                           = dimension
        self.index: Optional[faiss.Index]        = None
        self.metadata: list[dict]                = []
        self._id_to_pos: dict[int, int]          = {}
        self._tombstones: set[int]               = set()
        self._hashes: set[str]                   = set()
        self._next_id: int                       = 0
        self._dirty: int                         = 0
        self._lock                               = asyncio.Lock()
        self._flush_task: Optional[asyncio.Task] = None
        self.bm25                                = BM25Index()
        self._crystal_reps: dict[str, np.ndarray]   = {}
        self._crystal_access: dict[str, dict]        = {}
        self._crystal_ns: dict[str, str]             = {}   # crystal_id → namespace
        self._init_store()

    # ── Index lifecycle ────────────────────────────────────────────────────────
    def _new_index(self) -> "faiss.Index":
        base = faiss.IndexHNSWFlat(self.dimension, HNSW_M, faiss.METRIC_INNER_PRODUCT)
        base.hnsw.efConstruction = EF_CONSTRUCTION
        base.hnsw.efSearch       = EF_SEARCH
        return faiss.IndexIDMap2(base)

    def _init_store(self):
        os.makedirs(MEMORY_DIR, exist_ok=True)

        payload = None
        if os.path.exists(METADATA_PATH):
            try:
                with open(METADATA_PATH, "r") as f:
                    payload = json.load(f)
            except Exception as e:
                print(f"⚠️ Metadata load failed ({e}); starting fresh.")

        if isinstance(payload, dict) and payload.get("version") in (2, 3, STORE_VERSION):
            self.metadata        = payload.get("chunks", [])
            self._tombstones     = set(payload.get("tombstones", []))
            self._hashes         = set(payload.get("hashes", []))
            self._next_id        = int(payload.get("next_id", 0))
            self._id_to_pos      = {m["faiss_id"]: i for i, m in enumerate(self.metadata)}
            for cid, vec_list in (payload.get("crystal_reps") or {}).items():
                self._crystal_reps[cid] = np.array(vec_list, dtype="float32")
            self._crystal_access = payload.get("crystal_access") or {}
            self._crystal_ns     = payload.get("crystal_ns") or {}

            if os.path.exists(INDEX_PATH):
                print("💾 Loading existing HNSW vector index ...")
                try:
                    self.index = faiss.read_index(INDEX_PATH)
                    # Upgrade efSearch on loaded index
                    if hasattr(self.index, "index"):
                        try:
                            self.index.index.hnsw.efSearch = EF_SEARCH
                        except Exception:
                            pass
                except Exception as e:
                    print(f"⚠️ Index load failed ({e}); starting fresh.")
                    self.index = self._new_index()
            else:
                self.index = self._new_index()
        elif isinstance(payload, list):
            print("🔁 Migrating legacy vector store → HNSW v4 ...")
            self._migrate_legacy(payload)
        else:
            print(f"🆕 Creating new HNSW vector index (v{STORE_VERSION}, M={HNSW_M}, ef={EF_SEARCH}).")
            self.index = self._new_index()

        for chunk in self.metadata:
            if chunk["faiss_id"] in self._tombstones:
                continue
            tokens = chunk.get("tokens") or tokenize(chunk.get("text", ""))
            self.bm25.add(str(chunk["faiss_id"]), tokens)

    def _migrate_legacy(self, legacy_meta: list[dict]):
        self.index = self._new_index()
        if not os.path.exists(INDEX_PATH):
            return
        try:
            old = faiss.read_index(INDEX_PATH)
        except Exception as e:
            print(f"⚠️ Could not read legacy index: {e}")
            return

        n = old.ntotal
        if n == 0 or n != len(legacy_meta):
            print(f"⚠️ Legacy mismatch (n={n}, meta={len(legacy_meta)}); skipping.")
            return

        vectors = np.zeros((n, self.dimension), dtype="float32")
        for i in range(n):
            vectors[i] = old.reconstruct(i)
        ids = np.arange(n, dtype="int64")
        self.index.add_with_ids(vectors, ids)

        for i, meta in enumerate(legacy_meta):
            cid  = meta.get("id", f"legacy_{i}")
            text = meta.get("summary") or meta.get("title") or ""
            chunk = {
                "faiss_id":         int(i),
                "crystal_id":       cid,
                "chunk_index":      0,
                "title":            meta.get("title", ""),
                "text":             text,
                "tokens":           tokenize(text),
                "created_at":       meta.get("created_at"),
                "telegram_file_id": meta.get("telegram_file_id"),
                "tags":             meta.get("tags", []),
                "content_hash":     _hash_text(text),
                "namespace":        meta.get("namespace", ""),
            }
            self.metadata.append(chunk)
            self._id_to_pos[i] = len(self.metadata) - 1
            self._hashes.add(chunk["content_hash"])
            if cid not in self._crystal_access:
                self._crystal_access[cid] = {
                    "access_count": 0,
                    "last_accessed": None,
                    "created_at":   meta.get("created_at"),
                }

        self._next_id = n
        self._dirty   = n
        print(f"✅ Migrated {n} legacy vectors to HNSW v{STORE_VERSION}.")

    # ── Persistence ────────────────────────────────────────────────────────────
    async def _persist(self):
        async with self._lock:
            if self.index is None:
                return
            await asyncio.to_thread(faiss.write_index, self.index, INDEX_PATH)
            reps_serial = {
                cid: vec.tolist() for cid, vec in self._crystal_reps.items()
            }
            payload = {
                "version":        STORE_VERSION,
                "next_id":        self._next_id,
                "tombstones":     sorted(self._tombstones),
                "hashes":         sorted(self._hashes),
                "chunks":         self.metadata,
                "crystal_reps":   reps_serial,
                "crystal_access": self._crystal_access,
                "crystal_ns":     self._crystal_ns,
            }
            await asyncio.to_thread(_atomic_write_json, METADATA_PATH, payload)
            self._dirty = 0

    async def _maybe_flush(self):
        self._dirty += 1
        if self._dirty >= FLUSH_MAX_DIRTY:
            await self._persist()
            return
        if self._flush_task and not self._flush_task.done():
            return

        async def _debounced():
            try:
                await asyncio.sleep(FLUSH_DEBOUNCE_S)
                if self._dirty:
                    await self._persist()
            except asyncio.CancelledError:
                pass

        self._flush_task = asyncio.create_task(_debounced())

    async def flush(self):
        if self._flush_task and not self._flush_task.done():
            self._flush_task.cancel()
        await self._persist()

    # ── Mutations ──────────────────────────────────────────────────────────────
    async def add_crystal(
        self,
        crystal_id: str,
        title: str,
        text: str,
        extra_meta: dict | None = None,
        namespace: str = "",
    ) -> dict:
        chunks = chunk_text(text)
        if not chunks:
            return {"added": 0, "skipped_duplicates": 0, "crystal_id": crystal_id}

        new_chunks: list[tuple[int, str, str]] = []
        skipped = 0
        for idx, ch in enumerate(chunks):
            h = _hash_text(ch)
            if h in self._hashes:
                skipped += 1
                continue
            new_chunks.append((idx, ch, h))
            self._hashes.add(h)

        if not new_chunks:
            return {"added": 0, "skipped_duplicates": skipped, "crystal_id": crystal_id}

        texts   = [c for _, c, _ in new_chunks]
        vectors = await aembed_batch(texts)
        ids     = np.array(
            [self._next_id + i for i in range(len(new_chunks))], dtype="int64"
        )

        # T2-A: semantic near-duplicate check
        first_vec    = vectors[0]
        best_sim, best_existing = 0.0, None
        for existing_cid, rep_vec in self._crystal_reps.items():
            sim = _cosine_np(first_vec, rep_vec)
            if sim > best_sim:
                best_sim      = sim
                best_existing = existing_cid

        if best_sim >= DEDUP_THRESHOLD:
            print(
                f"🔁 Dedup: '{crystal_id}' is {best_sim:.3f} similar to "
                f"existing '{best_existing}'. Skipping."
            )
            for _, _, h in new_chunks:
                self._hashes.discard(h)
            return {
                "added":               0,
                "skipped_duplicates":  skipped,
                "crystal_id":          crystal_id,
                "dedup":               True,
                "dedup_similarity":    round(best_sim, 4),
                "existing_crystal_id": best_existing,
            }

        self._crystal_reps[crystal_id] = first_vec
        if namespace:
            self._crystal_ns[crystal_id] = namespace

        await asyncio.to_thread(self.index.add_with_ids, vectors, ids)

        extra_meta = extra_meta or {}
        for (chunk_idx, chunk_str, content_hash), faiss_id in zip(
            new_chunks, ids.tolist()
        ):
            tokens = tokenize(chunk_str)
            record = {
                "faiss_id":         int(faiss_id),
                "crystal_id":       crystal_id,
                "chunk_index":      chunk_idx,
                "title":            title,
                "text":             chunk_str,
                "tokens":           tokens,
                "created_at":       extra_meta.get("created_at"),
                "telegram_file_id": extra_meta.get("telegram_file_id"),
                "tags":             extra_meta.get("tags", []),
                "content_hash":     content_hash,
                "namespace":        namespace,
            }
            self.metadata.append(record)
            self._id_to_pos[int(faiss_id)] = len(self.metadata) - 1
            self.bm25.add(str(faiss_id), tokens)

        self._next_id += len(new_chunks)

        # T2-B: initialise access record
        self._crystal_access[crystal_id] = {
            "access_count": 0,
            "last_accessed": None,
            "created_at":    extra_meta.get("created_at") or _utcnow_iso(),
        }

        await self._maybe_flush()

        return {
            "added":              len(new_chunks),
            "skipped_duplicates": skipped,
            "crystal_id":         crystal_id,
            "dedup":              False,
            "namespace":          namespace,
        }

    async def remove_crystal(self, crystal_id: str) -> int:
        targets = [
            m["faiss_id"] for m in self.metadata
            if m["crystal_id"] == crystal_id
            and m["faiss_id"] not in self._tombstones
        ]
        if not targets:
            return 0

        try:
            sel = faiss.IDSelectorBatch(np.array(targets, dtype="int64"))
            await asyncio.to_thread(self.index.remove_ids, sel)
        except Exception:
            pass

        self._tombstones.update(targets)
        self.bm25.remove({str(t) for t in targets})

        for m in self.metadata:
            if m["crystal_id"] == crystal_id:
                self._hashes.discard(m.get("content_hash"))

        self._crystal_reps.pop(crystal_id, None)
        self._crystal_access.pop(crystal_id, None)
        self._crystal_ns.pop(crystal_id, None)

        await self._maybe_flush()
        return len(targets)

    # ── T2-B: Access tracking ──────────────────────────────────────────────────
    async def record_access(self, crystal_id: str) -> None:
        rec = self._crystal_access.get(crystal_id)
        if rec is None:
            rec = {"access_count": 0, "last_accessed": None, "created_at": None}
            self._crystal_access[crystal_id] = rec
        rec["access_count"]  = rec.get("access_count", 0) + 1
        rec["last_accessed"] = _utcnow_iso()
        await self._maybe_flush()

    def get_dormant_crystals(self, days: int = DORMANT_DAYS_DEFAULT) -> list[dict]:
        now = datetime.now(timezone.utc)
        dormant = []
        for cid, rec in self._crystal_access.items():
            if rec.get("access_count", 0) > 0:
                continue
            created_str = rec.get("created_at")
            if not created_str:
                continue
            try:
                created  = datetime.fromisoformat(created_str)
                age_days = (now - created).days
                if age_days >= days:
                    dormant.append({
                        "crystal_id": cid,
                        "created_at": created_str,
                        "age_days":   age_days,
                        "namespace":  self._crystal_ns.get(cid, ""),
                    })
            except Exception:
                continue
        dormant.sort(key=lambda x: x["age_days"], reverse=True)
        return dormant

    def get_access_record(self, crystal_id: str) -> dict:
        return dict(self._crystal_access.get(crystal_id) or {})

    # ── Search ─────────────────────────────────────────────────────────────────
    async def search_vectors(
        self,
        query: str,
        top_k: int = 20,
        namespace: str = "",
    ) -> list[dict]:
        if self.index is None or self.index.ntotal == 0:
            return []
        vec = await aembed_batch([query])
        D, I = await asyncio.to_thread(self.index.search, vec, top_k * 2)
        results: list[dict] = []
        for score, fid in zip(D[0].tolist(), I[0].tolist()):
            if fid < 0 or fid in self._tombstones:
                continue
            pos = self._id_to_pos.get(fid)
            if pos is None:
                continue
            chunk = self.metadata[pos]
            if namespace and chunk.get("namespace", "") != namespace:
                continue
            results.append({**chunk, "vector_score": float(score)})
            if len(results) >= top_k:
                break
        return results

    def search_bm25(self, query: str, top_k: int = 20, namespace: str = "") -> list[dict]:
        ranked = self.bm25.search(tokenize(query), top_k=top_k * 2 if namespace else top_k)
        out: list[dict] = []
        for fid_str, score in ranked:
            fid = int(fid_str)
            if fid in self._tombstones:
                continue
            pos = self._id_to_pos.get(fid)
            if pos is None:
                continue
            chunk = self.metadata[pos]
            if namespace and chunk.get("namespace", "") != namespace:
                continue
            out.append({**chunk, "bm25_score": float(score)})
            if len(out) >= top_k:
                break
        return out

    def get_chunks_for_crystal(self, crystal_id: str) -> list[dict]:
        return [
            m for m in self.metadata
            if m["crystal_id"] == crystal_id
            and m["faiss_id"] not in self._tombstones
        ]

    # ── Crystal listing (the Memory page and /memory/crystals read these) ──────────
    async def list_all_crystals(self) -> list[dict]:
        """One row per live crystal (newest first): id, title, namespace, tags, created_at. The chunks carry no source URLs or quality score."""
        rows: dict[str, dict] = {}
        for m in self.metadata:
            if m["faiss_id"] in self._tombstones:
                continue
            cid = m["crystal_id"]
            if cid in rows:
                continue
            acc = self._crystal_access.get(cid, {})
            rows[cid] = {
                "id": cid, "title": m.get("title") or "Untitled",
                "namespace": self._crystal_ns.get(cid, m.get("namespace") or ""),
                "tags": list(m.get("tags") or []), "telegram_file_id": m.get("telegram_file_id"),
                "created_at": m.get("created_at") or acc.get("created_at"),
                "source_urls": [], "quality_score": 0, "extra_meta": {},
            }
        return sorted(rows.values(), key=lambda r: r.get("created_at") or "", reverse=True)

    async def get_crystal(self, crystal_id: str) -> Optional[dict]:
        """A crystal's full text (its chunks in order), or None when it does not exist."""
        chunks = sorted(self.get_chunks_for_crystal(crystal_id), key=lambda m: m.get("chunk_index", 0))
        if not chunks:
            return None
        return {"id": crystal_id, "title": chunks[0].get("title"), "text": "\n".join(c.get("text", "") for c in chunks), "chunks": len(chunks)}

    # ── Namespace stats ────────────────────────────────────────────────────────
    def get_namespace_stats(self) -> dict[str, int]:
        counts: dict[str, int] = {}
        for cid in {m["crystal_id"] for m in self.metadata
                    if m["faiss_id"] not in self._tombstones}:
            ns = self._crystal_ns.get(cid, "")
            counts[ns or "_global"] = counts.get(ns or "_global", 0) + 1
        return counts

    def stats(self) -> dict:
        live = (self.index.ntotal - len(self._tombstones)) if self.index else 0
        total_accesses = sum(
            r.get("access_count", 0) for r in self._crystal_access.values()
        )
        return {
            "layer":            "semantic",
            "type":             "local",
            "technology":       f"FAISS HNSW v{STORE_VERSION} (M={HNSW_M}, efSearch={EF_SEARCH}) + BM25",
            "store_version":    STORE_VERSION,
            "total_vectors":    self.index.ntotal if self.index else 0,
            "live_vectors":     live,
            "tombstoned":       len(self._tombstones),
            "unique_crystals":  len({m["crystal_id"] for m in self.metadata}),
            "crystal_reps":     len(self._crystal_reps),
            "total_accesses":   total_accesses,
            "dormant_crystals": len(self.get_dormant_crystals(DORMANT_DAYS_DEFAULT)),
            "bm25_corpus_size": self.bm25.size,
            "dimension":        self.dimension,
            "embedding_backend": _embedding_backend(),     # 'dummy' = zero vectors, keyword-only memory
            "memory_dir":       MEMORY_DIR,
            "pending_writes":   self._dirty,
            "dedup_threshold":  DEDUP_THRESHOLD,
            "hnsw_m":           HNSW_M,
            "ef_search":        EF_SEARCH,
            "namespaces":       self.get_namespace_stats(),
        }


def _hash_text(text: str) -> str:
    norm = " ".join((text or "").lower().split())
    return hashlib.sha256(norm.encode("utf-8")).hexdigest()[:32]


def _atomic_write_json(path: str, data) -> None:
    tmp = f"{path}.tmp"
    with open(tmp, "w") as f:
        json.dump(data, f)
    os.replace(tmp, path)

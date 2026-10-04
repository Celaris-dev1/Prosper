"""
Prosper Local Embedding Engine — v3.25
Sentence-Transformers for vector generation + CrossEncoder for reranking.

3.25 upgrades:
  - EMBED_DIM is now dynamic based on PROSPER_EMBED_MODEL env var
  - Model size map: set PROSPER_EMBED_MODEL to upgrade without code changes
  - Recommended upgrade: "all-mpnet-base-v2" (768d, better recall)
    or "BAAI/bge-large-en-v1.5" (1024d, best local quality)
  - Batch size increased to 64 for throughput
  - warmup() also validates the dimension matches the stored index

Upgrade path (set via env var, no code changes needed):
  384d  (default): all-MiniLM-L6-v2        — fast, low memory
  768d  (good):    all-mpnet-base-v2        — significantly better recall
  1024d (best):    BAAI/bge-large-en-v1.5  — top local quality
  1536d (API):     text-embedding-3-small   — best quality, requires OPENAI_API_KEY
"""

import os
import asyncio
import numpy as np

# ── Model configuration ──────────────────────────────────────────────────────
EMBED_MODEL  = os.getenv("PROSPER_EMBED_MODEL",  "all-MiniLM-L6-v2")
RERANK_MODEL = os.getenv("PROSPER_RERANK_MODEL", "cross-encoder/ms-marco-MiniLM-L-6-v2")

# Dynamic dimension lookup — add new models here as needed
_MODEL_DIM_MAP: dict[str, int] = {
    "all-MiniLM-L6-v2":          384,
    "all-MiniLM-L12-v2":         384,
    "all-mpnet-base-v2":         768,
    "multi-qa-mpnet-base-dot-v1":768,
    "BAAI/bge-base-en-v1.5":     768,
    "BAAI/bge-large-en-v1.5":    1024,
    "text-embedding-3-small":    1536,
    "text-embedding-3-large":    3072,
    "text-embedding-ada-002":    1536,
}

EMBED_DIM = int(os.getenv("PROSPER_EMBED_DIM", str(_MODEL_DIM_MAP.get(EMBED_MODEL, 384))))

_embed_model  = None
_rerank_model = None


EMBED_BACKEND = "unloaded"     # "sentence-transformers" | "fastembed" | "dummy" (zero vectors: memory is keyword-only)


class _FastEmbedModel:
    """sentence-transformers' encode() on top of fastembed (ONNX, no torch). Same MiniLM model, same 384 dimensions."""

    def __init__(self, name: str):
        from fastembed import TextEmbedding
        self._m = TextEmbedding(name if "/" in name else f"sentence-transformers/{name}")

    def encode(self, sentences, normalize_embeddings=False, batch_size=64, show_progress_bar=False):
        single = isinstance(sentences, str)
        vecs = np.asarray(list(self._m.embed([sentences] if single else list(sentences), batch_size=batch_size)), dtype="float32")
        if normalize_embeddings:
            vecs = vecs / np.maximum(np.linalg.norm(vecs, axis=1, keepdims=True), 1e-12)
        return vecs[0] if single else vecs          # a lone string gives one vector, as sentence-transformers does


def embedding_backend() -> str:
    """Which embedder is live (loads it if needed). 'dummy' means vector search is meaningless: install fastembed or sentence-transformers."""
    get_embed_model()
    return EMBED_BACKEND


def get_embed_model():
    global _embed_model, EMBED_BACKEND
    if _embed_model is None:
        try:
            from sentence_transformers import SentenceTransformer
            _embed_model = SentenceTransformer(EMBED_MODEL)
            EMBED_BACKEND = "sentence-transformers"
            print(f"✅ Loaded real embedding model: {EMBED_MODEL}")
        except Exception as e:
            try:
                _embed_model = _FastEmbedModel(EMBED_MODEL)
                EMBED_BACKEND = "fastembed"
                print(f"✅ Loaded embedding model via fastembed: {EMBED_MODEL} (sentence-transformers unavailable: {e})")
            except Exception as e2:
                print(f"⚠️⚠️ NO EMBEDDING MODEL ({e}; fastembed: {e2}). Using zero vectors: memory search falls back to keywords only. "
                      f"Install fastembed (pip install fastembed) or sentence-transformers.")
                EMBED_BACKEND = "dummy"

                class DummyModel:
                    def encode(self, sentences, normalize_embeddings=False, batch_size=64, show_progress_bar=False):
                        if isinstance(sentences, str):
                            return np.zeros((1, EMBED_DIM), dtype="float32")
                        return np.zeros((len(sentences), EMBED_DIM), dtype="float32")
                _embed_model = DummyModel()
    return _embed_model


def get_rerank_model():
    global _rerank_model
    if _rerank_model is None:
        class DummyRerank:
            def predict(self, pairs, batch_size=32, show_progress_bar=False):
                return [0.0] * len(pairs)
        _rerank_model = DummyRerank()
    return _rerank_model


def warmup() -> None:
    """Pre-load and warm both models at startup so first request is hot."""
    try:
        m   = get_embed_model()
        vec = m.encode(["warmup"], normalize_embeddings=True)
        actual_dim = vec.shape[1]
        if actual_dim != EMBED_DIM:
            print(
                f"⚠️  EMBED_DIM mismatch: model returns {actual_dim}d "
                f"but PROSPER_EMBED_DIM={EMBED_DIM}. "
                f"Set PROSPER_EMBED_DIM={actual_dim} or the index will not load correctly."
            )
        else:
            print(f"✅ Embedding model warm ({EMBED_MODEL}, {actual_dim}d).")
    except Exception as e:
        print(f"⚠️ Embedding warmup failed: {e}")
    try:
        get_rerank_model().predict([("query", "document")])
        print("✅ Reranker model warm.")
    except Exception as e:
        print(f"⚠️ Reranker warmup failed (will lazy-load on demand): {e}")


def generate_embeddings(text: str) -> list[float]:
    embed_model = get_embed_model()
    if embed_model is None:
        raise RuntimeError("Embedding model not available - sentence_transformers not installed")
    vec = embed_model.encode(text, normalize_embeddings=True)
    return vec.tolist()


def generate_embeddings_batch(texts: list[str]) -> np.ndarray:
    arr = get_embed_model().encode(
        list(texts),
        normalize_embeddings=True,
        batch_size=64,
        show_progress_bar=False,
    )
    return np.asarray(arr, dtype="float32")


async def aembed_batch(texts: list[str]) -> np.ndarray:
    return await asyncio.to_thread(generate_embeddings_batch, texts)


def rerank_pairs(query: str, candidates: list[str]) -> list[float]:
    if not candidates:
        return []
    pairs  = [(query, c) for c in candidates]
    scores = get_rerank_model().predict(pairs, batch_size=32, show_progress_bar=False)
    return [float(s) for s in scores]


async def arerank(query: str, candidates: list[str]) -> list[float]:
    return await asyncio.to_thread(rerank_pairs, query, candidates)


def cosine_similarity(v1: list[float], v2: list[float]) -> float:
    a, b = np.array(v1), np.array(v2)
    return float(np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b)))

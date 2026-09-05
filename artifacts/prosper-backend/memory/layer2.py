"""
Layer 2 — Working Memory (Active / Upstash Redis)

30-90 day retention. Stores task states, Knowledge Crystal search hooks,
and user preferences.

Features:
    - Redis-backed persistent storage via Upstash REST API
    - In-memory fallback when Redis is unavailable
    - Task state management with 7-day TTL
    - Knowledge Crystal hooks with vector-semantic search (T1-A upgrade)
    - User preferences with 1-year TTL

Upgrade T1-A: search_crystal_hooks now uses cosine similarity over stored
embeddings instead of keyword substring matching. Embeddings are stored
alongside hooks at archive time and loaded for fast in-memory cosine ranking.

Usage:
    >>> working = WorkingMemory()
    >>> await working.set("task:123", {"status": "pending"})
    >>> task = await working.get("task:123")

Environment:
    - UPSTASH_REDIS_REST_URL: Upstash Redis REST URL
    - UPSTASH_REDIS_REST_TOKEN: Upstash Redis REST Token
"""
import os
import json
import httpx
import asyncio
import math
from typing import Any, AsyncIterator, Optional
from datetime import datetime, timezone


def _utcnow_iso() -> str:
    return datetime.now(timezone.utc).isoformat()

UPSTASH_URL   = os.getenv("UPSTASH_REDIS_REST_URL", "")
UPSTASH_TOKEN = os.getenv("UPSTASH_REDIS_REST_TOKEN", "")
REDIS_URL = os.getenv("REDIS_URL", "")

# Default TTL: 60 days
DEFAULT_TTL = 60 * 24 * 60 * 60

# Cosine similarity threshold for semantic search results
SEMANTIC_SIMILARITY_THRESHOLD = 0.25


def _cosine_similarity(a: list[float], b: list[float]) -> float:
    """Pure-Python cosine similarity for two equal-length vectors."""
    if not a or not b or len(a) != len(b):
        return 0.0
    dot = sum(x * y for x, y in zip(a, b))
    mag_a = math.sqrt(sum(x * x for x in a))
    mag_b = math.sqrt(sum(x * x for x in b))
    if mag_a == 0.0 or mag_b == 0.0:
        return 0.0
    return dot / (mag_a * mag_b)


def _keyword_match_score(query: str, hook: dict) -> float:
    """Fallback keyword scoring when no embeddings are stored."""
    searchable = (
        f"{hook.get('title', '')} {hook.get('summary', '')} "
        f"{' '.join(hook.get('tags', []))}"
    ).lower()
    words = [w for w in query.lower().split() if len(w) > 2]
    if not words:
        return 0.0
    hits = sum(1 for w in words if w in searchable)
    return hits / len(words)


class WorkingMemory:
    """
    Upstash Redis via REST API with retry logic and in-memory fallback.
    No persistent Redis client needed — pure HTTP calls.
    """

    def __init__(self):
        self.base_url = UPSTASH_URL.rstrip("/")
        self.headers  = {
            "Authorization": f"Bearer {UPSTASH_TOKEN}",
            "Content-Type": "application/json",
        }
        self._fallback_cache: dict = {}
        self._available = True
        # Local Redis/valkey client (redis://...). Used when Upstash REST
        # credentials are not configured — v1.txt §1.8: the layer used to
        # silently fall to the in-process cache whenever UPSTASH_* was empty,
        # even with a healthy local Redis on REDIS_URL.
        self._redis = None
        if not (self.base_url and UPSTASH_TOKEN) and REDIS_URL:
            try:
                import redis.asyncio as aioredis
                self._redis = aioredis.from_url(
                    REDIS_URL,
                    decode_responses=True,
                    socket_connect_timeout=3,
                    socket_timeout=10,
                )
            except Exception:
                self._redis = None

    async def connect(self) -> None:
        if self._redis is not None:
            try:
                await self._redis.ping()
            except Exception:
                # Don't hold a dead client; ops will use the in-memory
                # fallback until a later _cmd retry succeeds.
                pass

    async def ping(self) -> bool:
        """Test Redis connectivity. Raises on failure."""
        result = await self._cmd("PING")
        return result == "PONG" or result is not None

    async def _cmd(self, *args, max_retries: int = 3) -> Any:
        """Execute a Redis command via Upstash REST API with retry logic."""
        # Local Redis/valkey path: healthy local server beats the fallback
        # cache whenever Upstash is unconfigured.
        if self._redis is not None:
            last_error = None
            for attempt in range(max_retries):
                try:
                    result = await self._redis.execute_command(*args)
                    self._available = True
                    return result
                except Exception as e:
                    last_error = e
                    await asyncio.sleep(0.1)
            self._available = False
            raise last_error

        if not self.base_url or not UPSTASH_TOKEN:
            raise RuntimeError(
                "No Redis backend configured. Set UPSTASH_REDIS_REST_URL and "
                "UPSTASH_REDIS_REST_TOKEN (Upstash REST), or REDIS_URL (local "
                "Redis/valkey)."
            )

        last_error = None
        for attempt in range(max_retries):
            try:
                async with httpx.AsyncClient(timeout=10) as client:
                    resp = await client.post(
                        self.base_url,
                        headers=self.headers,
                        json=list(args),
                    )
                    resp.raise_for_status()
                    self._available = True
                    return resp.json().get("result")
            except Exception as e:
                last_error = e
                if attempt < max_retries - 1:
                    await asyncio.sleep(0.5 * (2 ** attempt))

        self._available = False
        raise last_error

    # ── Core Ops ───────────────────────────────────────────
    async def set(self, key: str, value: Any, ttl: int = DEFAULT_TTL) -> None:
        serialized = json.dumps(value) if not isinstance(value, str) else value
        try:
            await self._cmd("SET", key, serialized, "EX", ttl)
        except Exception:
            self._fallback_cache[key] = {"value": serialized, "ttl": ttl}
            print(f"⚠️ Redis unavailable, using fallback cache for set: {key}")

    async def get(self, key: str) -> Optional[Any]:
        try:
            result = await self._cmd("GET", key)
            if result is None:
                return None
            try:
                return json.loads(result)
            except (json.JSONDecodeError, TypeError):
                return result
        except Exception:
            cached = self._fallback_cache.get(key)
            if cached:
                try:
                    return json.loads(cached["value"])
                except Exception:
                    return cached["value"]
            return None

    async def delete(self, key: str) -> None:
        try:
            await self._cmd("DEL", key)
        except Exception:
            self._fallback_cache.pop(key, None)

    async def exists(self, key: str) -> bool:
        try:
            result = await self._cmd("EXISTS", key)
            return bool(result)
        except Exception:
            return key in self._fallback_cache

    async def keys(self, pattern: str = "*") -> list:
        """Non-blocking pattern listing via SCAN. KEYS is O(N) and blocks Redis."""
        try:
            results: list = []
            async for k in self.scan_keys(pattern):
                results.append(k)
            return results
        except Exception:
            return list(self._fallback_cache.keys())

    async def scan_keys(self, pattern: str = "*", count: int = 100) -> AsyncIterator[str]:
        """Iterate keys with SCAN. Cooperative, doesn't block other Redis traffic."""
        cursor = "0"
        first = True
        while first or cursor != "0":
            first = False
            try:
                result = await self._cmd("SCAN", cursor, "MATCH", pattern, "COUNT", count)
            except Exception:
                for k in list(self._fallback_cache.keys()):
                    yield k
                return
            if not result or not isinstance(result, list) or len(result) < 2:
                return
            cursor = str(result[0])
            for k in result[1] or []:
                yield k

    async def ttl(self, key: str) -> int:
        try:
            return await self._cmd("TTL", key) or -1
        except Exception:
            cached = self._fallback_cache.get(key)
            return cached["ttl"] if cached else -1

    # ── Knowledge Crystal Hooks ────────────────────────────
    async def store_crystal_hook(
        self,
        crystal_id: str,
        hook: dict,
        embedding: Optional[list[float]] = None,
    ) -> None:
        """
        Store a Search Hook for a Knowledge Crystal.

        hook = {
            "id": str,
            "title": str,
            "summary": str (100-word search hook),
            "telegram_message_id": int,
            "telegram_file_id": str,
            "created_at": str,
            "tags": list[str],
            "source_urls": list[str],
        }

        embedding: optional pre-computed embedding vector for the hook text.
        When provided, stored alongside the hook and used for semantic search
        instead of keyword matching (T1-A upgrade).
        """
        payload = dict(hook)
        if embedding is not None:
            payload["_embedding"] = embedding

        key = f"crystal:hook:{crystal_id}"
        await self.set(key, payload, ttl=90 * 24 * 60 * 60)  # 90 days

        # Also add to the global crystal index
        index_key = "crystal:index"
        index = await self.get(index_key) or []
        if crystal_id not in index:
            index.append(crystal_id)
        await self.set(index_key, index, ttl=90 * 24 * 60 * 60)

    async def search_crystal_hooks(
        self,
        query: str,
        top_k: int = 10,
        query_embedding: Optional[list[float]] = None,
    ) -> list[dict]:
        """
        Search stored crystal hooks using semantic cosine similarity (T1-A).

        If hooks contain stored embeddings AND query_embedding is provided,
        ranks by cosine similarity. Falls back to keyword scoring gracefully
        so existing hooks without embeddings still surface.

        Args:
            query: Natural language query string.
            top_k: Maximum number of hooks to return.
            query_embedding: Pre-computed query embedding. When provided,
                enables semantic ranking. Caller (e.g. retrieval pipeline)
                should compute this with aembed_batch([query])[0].tolist().
        """
        index = await self.get("crystal:index") or []
        if not index:
            return []

        # Load all hooks (parallel fetch for speed)
        tasks = [self.get(f"crystal:hook:{cid}") for cid in index]
        raw_hooks = await asyncio.gather(*tasks, return_exceptions=True)

        scored: list[tuple[float, dict]] = []
        has_embeddings = False

        for hook in raw_hooks:
            if not hook or isinstance(hook, Exception):
                continue

            hook_emb = hook.get("_embedding")
            if hook_emb and query_embedding:
                score = _cosine_similarity(query_embedding, hook_emb)
                has_embeddings = True
            else:
                score = _keyword_match_score(query, hook)

            if score > SEMANTIC_SIMILARITY_THRESHOLD or (
                not has_embeddings and score > 0.0
            ):
                # Return hook without internal embedding field
                clean = {k: v for k, v in hook.items() if k != "_embedding"}
                scored.append((score, clean))

        scored.sort(key=lambda x: x[0], reverse=True)
        return [hook for _, hook in scored[:top_k]]

    async def get_all_crystal_hooks(self) -> list[dict]:
        index = await self.get("crystal:index") or []
        hooks = []
        for cid in index:
            hook = await self.get(f"crystal:hook:{cid}")
            if hook:
                # Strip internal embedding before returning
                clean = {k: v for k, v in hook.items() if k != "_embedding"}
                hooks.append(clean)
        return hooks

    # ── Task State ─────────────────────────────────────────
    async def set_task(self, task_id: str, state: dict) -> None:
        await self.set(f"task:{task_id}", state, ttl=7 * 24 * 60 * 60)  # 7 days

    async def get_task(self, task_id: str) -> Optional[dict]:
        return await self.get(f"task:{task_id}")

    async def update_task_status(
        self, task_id: str, status: str, progress: int = 0
    ) -> None:
        task = await self.get_task(task_id) or {}
        task["status"]     = status
        task["progress"]   = progress
        task["updated_at"] = _utcnow_iso()
        await self.set_task(task_id, task)

    # ── User Preferences ───────────────────────────────────
    async def set_preference(self, key: str, value: Any) -> None:
        await self.set(f"pref:{key}", value, ttl=365 * 24 * 60 * 60)  # 1 year

    async def get_preference(self, key: str, default: Any = None) -> Any:
        result = await self.get(f"pref:{key}")
        return result if result is not None else default

    def stats(self) -> dict:
        return {
            "layer":               "working",
            "type":                "active",
            "technology":          "Upstash Redis (REST) + vector semantic search",
            "retention":           "30-90 days",
            "configured":          bool(UPSTASH_URL and UPSTASH_TOKEN),
            "available":           self._available,
            "fallback_cache_size": len(self._fallback_cache),
            "search_mode":         "cosine_similarity (T1-A)",
        }


async def cleanup_stale_working_memory(working_memory, max_keys: int = 5000) -> int:
    """
    Evict oldest working memory keys when total count exceeds max_keys.
    Prevents unbounded memory growth on long-running instances.
    Call from a background task or during idle periods.
    """
    try:
        idx = await working_memory.get("__key_index__") or []
        if len(idx) <= max_keys:
            return 0
        to_remove = idx[: len(idx) - max_keys]
        for k in to_remove:
            try:
                await working_memory.delete(k)
            except Exception:
                pass
        await working_memory.set("__key_index__", idx[len(to_remove):], ttl=90 * 24 * 3600)
        return len(to_remove)
    except Exception:
        return 0

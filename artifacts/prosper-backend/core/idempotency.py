"""
Idempotency Cache
=================
Tiny in-memory keyed cache so a client that retries `POST /build/start` or
`POST /foreman/start` with the same `Idempotency-Key` header gets back the
same job instead of starting a duplicate run.

Why it matters for free-tier users:
    Free LLM API keys have hard daily quotas. A naive client that retries on
    a network timeout can burn an entire day's worth of quota by kicking off
    the same expensive build five times. This cache is the cheap fix.

Design:
    - Keys are scoped by `namespace` (e.g. "build", "foreman") so two
      different endpoints can use the same key without colliding.
    - Entries TTL out after `IDEMPOTENCY_TTL_SECONDS` (default 1 hour).
    - Eviction is lazy (on every `get`/`put`) to avoid background tasks.
    - Cap of 1024 entries per namespace; oldest evicted first.
"""

from __future__ import annotations

import os
import time
from typing import Any, Dict, Optional, Tuple

IDEMPOTENCY_TTL_SECONDS = int(os.getenv("PROSPER_IDEMPOTENCY_TTL", "3600"))
IDEMPOTENCY_MAX_ENTRIES = int(os.getenv("PROSPER_IDEMPOTENCY_MAX", "1024"))


class IdempotencyCache:
    """Thread/coroutine-safe by virtue of GIL + simple dict ops only."""

    def __init__(self, ttl: int = IDEMPOTENCY_TTL_SECONDS, max_entries: int = IDEMPOTENCY_MAX_ENTRIES):
        self._ttl = ttl
        self._max = max_entries
        # (namespace, key) -> (value, expires_at)
        self._store: Dict[Tuple[str, str], Tuple[Any, float]] = {}

    def _evict(self) -> None:
        now = time.time()
        # Drop expired.
        expired = [k for k, (_, exp) in self._store.items() if exp <= now]
        for k in expired:
            del self._store[k]
        # Drop oldest while over cap.
        if len(self._store) > self._max:
            ordered = sorted(self._store.items(), key=lambda kv: kv[1][1])
            for k, _ in ordered[: len(self._store) - self._max]:
                del self._store[k]

    def get(self, namespace: str, key: str) -> Optional[Any]:
        if not key:
            return None
        self._evict()
        entry = self._store.get((namespace, key))
        if entry is None:
            return None
        value, expires_at = entry
        if expires_at <= time.time():
            del self._store[(namespace, key)]
            return None
        return value

    def put(self, namespace: str, key: str, value: Any) -> None:
        if not key:
            return
        self._evict()
        self._store[(namespace, key)] = (value, time.time() + self._ttl)


# Process-wide singleton. Idempotency state is intentionally per-process: it
# is a "did this just happen N seconds ago" cache, not a long-term ledger.
_GLOBAL = IdempotencyCache()


def cache() -> IdempotencyCache:
    return _GLOBAL

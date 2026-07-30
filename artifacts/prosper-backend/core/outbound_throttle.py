"""
Outbound Throttle — V28 HuggingFace Protection
================================================
Prevents the /search and /act routes from triggering HF's abuse detection
by rate-limiting all outbound HTTP requests.

Controls:
  Global concurrency: max N simultaneous outbound fetches (default 4)
  Per-host delay:     min milliseconds between requests to the same host
  Per-host burst:     max requests per minute to any single host
  Domain blocklist:   comma-separated PROSPER_OUTBOUND_BLOCKED_DOMAINS

All values are env-var overridable, so you can tune from HF Secrets
without touching code.

Usage:
    from core.outbound_throttle import throttle, OutboundBlocked

    async with throttle(url):
        resp = await client.get(url)
"""
from __future__ import annotations

import asyncio
import os
import time
from collections import defaultdict, deque
from contextlib import asynccontextmanager
from urllib.parse import urlparse

# ── Configuration ────────────────────────────────────────────────────
GLOBAL_CONCURRENCY     = int(os.getenv("PROSPER_OUTBOUND_GLOBAL_CONCURRENCY", "4"))
PER_HOST_DELAY_MS      = int(os.getenv("PROSPER_OUTBOUND_PER_HOST_DELAY_MS",  "1200"))
PER_HOST_BURST_PER_MIN = int(os.getenv("PROSPER_OUTBOUND_MAX_PER_HOST_BURST", "20"))
SEARCH_MAX_SOURCES     = int(os.getenv("PROSPER_SEARCH_MAX_SOURCES",           "8"))
ACT_BROWSE_DELAY_MS    = int(os.getenv("PROSPER_ACT_BROWSE_DELAY_MS",          "800"))
BLOCKED_DOMAINS_RAW    = os.getenv("PROSPER_OUTBOUND_BLOCKED_DOMAINS", "")

_BLOCKED: set[str] = {
    d.strip().lower() for d in BLOCKED_DOMAINS_RAW.split(",") if d.strip()
}

# ── Shared state ────────────────────────────────────────────────────
_global_sem = asyncio.Semaphore(GLOBAL_CONCURRENCY)
_last_hit:  dict[str, float]    = {}          # host → last request timestamp
_hit_window: dict[str, deque]   = defaultdict(deque)  # host → deque of timestamps
_host_locks: dict[str, asyncio.Lock] = {}


def _get_host_lock(host: str) -> asyncio.Lock:
    if host not in _host_locks:
        _host_locks[host] = asyncio.Lock()
    return _host_locks[host]


def _host(url: str) -> str:
    try:
        return urlparse(url).hostname or url
    except Exception:
        return url


class OutboundBlocked(Exception):
    """Raised when a request is blocked by the throttle."""


def _check_blocked(host: str) -> None:
    for blocked in _BLOCKED:
        if host == blocked or host.endswith("." + blocked):
            raise OutboundBlocked(f"Domain {host} is in the outbound blocklist.")


def _check_burst(host: str) -> bool:
    """Return True if under burst limit, False if over."""
    now    = time.monotonic()
    cutoff = now - 60.0
    window = _hit_window[host]
    while window and window[0] < cutoff:
        window.popleft()
    return len(window) < PER_HOST_BURST_PER_MIN


def _record_hit(host: str) -> None:
    now = time.monotonic()
    _last_hit[host]    = now
    _hit_window[host].append(now)


@asynccontextmanager
async def throttle(url: str):
    """
    Async context manager. Acquires global semaphore + per-host lock,
    enforces delay + burst check, then yields.

    Usage:
        async with throttle(url):
            resp = await client.get(url)
    """
    host = _host(url)
    _check_blocked(host)

    lock = _get_host_lock(host)

    async with _global_sem:
        async with lock:
            # Per-host burst guard
            if not _check_burst(host):
                # Emit event and fail fast rather than queue up
                try:
                    from core.event_bus import publish_sync
                    publish_sync("outbound.burst_limit", host=host)
                except Exception:
                    pass
                raise OutboundBlocked(
                    f"Per-host burst limit ({PER_HOST_BURST_PER_MIN}/min) reached for {host}. "
                    "Try again in a moment."
                )

            # Per-host delay enforcement
            last = _last_hit.get(host, 0)
            wait = (PER_HOST_DELAY_MS / 1000) - (time.monotonic() - last)
            if wait > 0:
                await asyncio.sleep(wait)

            _record_hit(host)

            # Emit telemetry
            try:
                from core.event_bus import publish_sync
                publish_sync("outbound.request", host=host)
            except Exception:
                pass

            yield


def stats() -> dict:
    """Return current throttle state for the inspector endpoint."""
    return {
        "global_concurrency":     GLOBAL_CONCURRENCY,
        "per_host_delay_ms":      PER_HOST_DELAY_MS,
        "per_host_burst_per_min": PER_HOST_BURST_PER_MIN,
        "blocked_domains":        list(_BLOCKED),
        "known_hosts":            len(_last_hit),
        "hosts": {
            host: {
                "last_hit_ago_s": round(time.monotonic() - ts, 1),
                "hits_last_min":  len([t for t in _hit_window.get(host, [])
                                       if t > time.monotonic() - 60]),
            }
            for host, ts in _last_hit.items()
        },
    }

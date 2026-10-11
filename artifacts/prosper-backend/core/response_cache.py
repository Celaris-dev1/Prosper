"""
Response Cache — Phase 1: Runtime Cost Intelligence
====================================================
SHA256-keyed in-memory + optional disk cache for LLM responses.
Prevents redundant identical calls in retry loops.
"""
from __future__ import annotations
import hashlib
import json
import os
from core.paths import DATA_ROOT
import time
from pathlib import Path
from threading import Lock
from typing import Optional

_TTL_BY_MODE = {
    "plan":     int(os.getenv("PROSPER_CACHE_TTL_PLAN",     "600")),
    "research": int(os.getenv("PROSPER_CACHE_TTL_RESEARCH", "3600")),
    "code":     int(os.getenv("PROSPER_CACHE_TTL_CODE",     "300")),
    "act":      int(os.getenv("PROSPER_CACHE_TTL_ACT",      "0")),    # never cache actions
    "default":  int(os.getenv("PROSPER_CACHE_TTL_DEFAULT",  "300")),
}

_DISK_CACHE_DIR = Path(os.getenv("PROSPER_WORKSPACE_DIR", DATA_ROOT)) / "llm_cache"

_store: dict[str, tuple[float, str]] = {}   # key → (expires_at, response)
_hits = 0
_misses = 0
_lock = Lock()


def _make_key(model: str, messages: list[dict], mode: str) -> str:
    payload = json.dumps({"model": model, "messages": messages, "mode": mode}, sort_keys=True)
    return hashlib.sha256(payload.encode()).hexdigest()


def get(model: str, messages: list[dict], mode: str) -> Optional[str]:
    global _hits, _misses
    ttl = _TTL_BY_MODE.get(mode, _TTL_BY_MODE["default"])
    if ttl == 0:
        return None
    key = _make_key(model, messages, mode)
    with _lock:
        entry = _store.get(key)
        if entry and time.monotonic() < entry[0]:
            resp = entry[1]
            # Never serve a cached EMPTY/whitespace response — an empty model
            # reply is a transient anomaly (e.g. Fireworks returning a silent
            # 200 with empty content on reasoning models); caching it would
            # poison every retry with the same dead response.
            if resp and resp.strip():
                _hits += 1
                return resp
            _store.pop(key, None)
    # Try disk cache (same non-empty guard)
    disk_path = _DISK_CACHE_DIR / f"{key}.txt"
    if disk_path.exists():
        try:
            parts = disk_path.read_text(encoding="utf-8").split("\n", 1)
            if len(parts) == 2 and float(parts[0]) > time.time():
                response = parts[1]
                if response and response.strip():
                    with _lock:
                        _store[key] = (time.monotonic() + ttl, response)
                        _hits += 1
                    return response
                disk_path.unlink(missing_ok=True)
        except Exception:
            pass
    with _lock:
        _misses += 1
    return None


def set(model: str, messages: list[dict], mode: str, response: str) -> None:
    if not response or not response.strip():
        # Never cache an empty response — it is a transient failure, not a value.
        # Caching it would make every retry of the same prompt immediately
        # return the dead empty string and fail units that would otherwise pass.
        return
    ttl = _TTL_BY_MODE.get(mode, _TTL_BY_MODE["default"])
    if ttl == 0:
        return
    key = _make_key(model, messages, mode)
    exp = time.monotonic() + ttl
    with _lock:
        _store[key] = (exp, response)
    # Write to disk cache
    try:
        _DISK_CACHE_DIR.mkdir(parents=True, exist_ok=True)
        disk_path = _DISK_CACHE_DIR / f"{key}.txt"
        disk_path.write_text(f"{time.time() + ttl}\n{response}", encoding="utf-8")
    except Exception:
        pass


def invalidate_all() -> int:
    with _lock:
        n = len(_store)
        _store.clear()
    return n


def stats() -> dict:
    with _lock:
        live = sum(1 for exp, _ in _store.values() if exp > time.monotonic())
        return {
            "total_entries": len(_store),
            "live_entries": live,
            "hits": _hits,
            "misses": _misses,
            "hit_rate": round(_hits / max(1, _hits + _misses), 3),
        }

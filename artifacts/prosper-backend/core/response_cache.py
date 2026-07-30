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

_DISK_CACHE_DIR = Path(os.getenv("PROSPER_WORKSPACE_DIR", "/data")) / "llm_cache"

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
            _hits += 1
            return entry[1]
    # Try disk cache
    disk_path = _DISK_CACHE_DIR / f"{key}.txt"
    if disk_path.exists():
        try:
            parts = disk_path.read_text(encoding="utf-8").split("\n", 1)
            if len(parts) == 2 and float(parts[0]) > time.time():
                response = parts[1]
                with _lock:
                    _store[key] = (time.monotonic() + ttl, response)
                    _hits += 1
                return response
        except Exception:
            pass
    with _lock:
        _misses += 1
    return None


def set(model: str, messages: list[dict], mode: str, response: str) -> None:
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

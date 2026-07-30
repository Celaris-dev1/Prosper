"""
Task Namespace — Phase 2: PRE Stability
========================================
Wraps WorkingMemory (Layer 2) with a per-task key prefix so that concurrent
autonomous tasks cannot read or overwrite each other's scratch state.
"""
from __future__ import annotations
from typing import Any, Optional


class NamespacedMemory:
    """
    Thin wrapper around WorkingMemory that prefixes all keys with
    `task:{task_id}:` to provide isolation between concurrent tasks.

    Usage:
        ns = NamespacedMemory(working_memory, task_id="abc123")
        await ns.set("scratch", {"step": 1})
        val = await ns.get("scratch")
    """

    def __init__(self, working_memory, task_id: str):
        self._wm = working_memory
        self._prefix = f"task:{task_id}:"

    def _key(self, key: str) -> str:
        return f"{self._prefix}{key}"

    async def set(self, key: str, value: Any, ttl: Optional[int] = None) -> None:
        if ttl is not None:
            await self._wm.set(self._key(key), value, ttl=ttl)
        else:
            await self._wm.set(self._key(key), value)

    async def get(self, key: str, default: Any = None) -> Any:
        return await self._wm.get(self._key(key), default)

    async def delete(self, key: str) -> None:
        await self._wm.delete(self._key(key))

    async def clear_namespace(self) -> int:
        """Remove all keys belonging to this task namespace. Returns count deleted."""
        try:
            keys = await self._wm.list_keys(prefix=self._prefix)
            for k in keys:
                await self._wm.delete(k)
            return len(keys)
        except Exception:
            return 0

    # ── Passthrough for methods the autonomous runner calls directly ──
    async def store_crystal_hook(self, *a, **kw):
        return await self._wm.store_crystal_hook(*a, **kw)

    async def search_crystal_hooks(self, *a, **kw):
        return await self._wm.search_crystal_hooks(*a, **kw)

    def stats(self) -> dict:
        return {**self._wm.stats(), "namespace": self._prefix}

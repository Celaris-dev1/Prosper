"""
Deadlock Detector — Phase 5: MASTER Coordination
=================================================
Maintains a directed wait-for graph: mission → waiting_for → worker/capability.
Detects cycles (deadlocks) every PROSPER_DEADLOCK_CHECK_INTERVAL_SECONDS.
When a deadlock is found, the lowest-priority mission in the cycle is cancelled.
"""
from __future__ import annotations
import asyncio
import os
import time
from collections import defaultdict
from typing import Optional

_CHECK_INTERVAL = float(os.getenv("PROSPER_DEADLOCK_CHECK_INTERVAL_SECONDS", "10"))

# wait_for_graph[mission_id] = set of resource_ids (worker_name or capability)
_wait_for: dict[str, set[str]] = defaultdict(set)
# held_by[resource_id] = mission_id
_held_by: dict[str, str] = {}
# mission priorities: higher = more important
_priorities: dict[str, int] = {}

_running = False
_task: Optional[asyncio.Task] = None


def register_wait(mission_id: str, resource_id: str, priority: int = 2) -> None:
    _wait_for[mission_id].add(resource_id)
    _priorities[mission_id] = priority


def register_hold(resource_id: str, mission_id: str) -> None:
    _held_by[resource_id] = mission_id


def release(mission_id: str) -> None:
    _wait_for.pop(mission_id, None)
    _priorities.pop(mission_id, None)
    dead = [r for r, m in _held_by.items() if m == mission_id]
    for r in dead:
        _held_by.pop(r, None)


def _find_cycle() -> Optional[list[str]]:
    """Return a cycle as a list of mission_ids, or None."""
    visited: set[str] = set()
    stack:   set[str] = set()

    def dfs(node: str, path: list[str]) -> Optional[list[str]]:
        visited.add(node)
        stack.add(node)
        path.append(node)
        for resource in _wait_for.get(node, set()):
            holder = _held_by.get(resource)
            if holder is None:
                continue
            if holder not in visited:
                result = dfs(holder, path)
                if result:
                    return result
            elif holder in stack:
                # cycle found
                idx = path.index(holder)
                return path[idx:]
        stack.discard(node)
        path.pop()
        return None

    for mission in list(_wait_for.keys()):
        if mission not in visited:
            result = dfs(mission, [])
            if result:
                return result
    return None


def _lowest_priority_in_cycle(cycle: list[str]) -> str:
    return min(cycle, key=lambda m: _priorities.get(m, 0))


async def _check_loop(on_deadlock=None) -> None:
    while _running:
        await asyncio.sleep(_CHECK_INTERVAL)
        cycle = _find_cycle()
        if cycle:
            victim = _lowest_priority_in_cycle(cycle)
            from core.event_bus import publish
            await publish("deadlock.detected", cycle=cycle, victim=victim)
            release(victim)
            if on_deadlock:
                await on_deadlock(victim, cycle)


def start(on_deadlock=None) -> None:
    global _running, _task
    if _running:
        return
    _running = True
    _task = asyncio.ensure_future(_check_loop(on_deadlock))


def stop() -> None:
    global _running
    _running = False
    if _task and not _task.done():
        _task.cancel()


def graph_snapshot() -> dict:
    return {
        "wait_for": {k: list(v) for k, v in _wait_for.items()},
        "held_by":  dict(_held_by),
        "priorities": dict(_priorities),
    }

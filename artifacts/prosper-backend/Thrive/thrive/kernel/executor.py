"""Executor gateway with idempotency (assessment 2.3).

Every action has an immutable action_id, canonical args + args_hash, tool/
policy version, idempotency_key. Duplicate keys return the stored result.
Timeouts do NOT prove failure — they mark `timeout_unresolved` for
reconciliation instead of asserting failure.
"""
from __future__ import annotations

import asyncio
import contextvars
import threading
from dataclasses import dataclass

from ..ids import args_hash, canonical_json, idempotency_key, iso, new_id
from .policy import PolicyDecision

# ContextVars (not thread-locals) carry the goal/tool identity into
# the handler — survives asyncio.run and asyncio.to_thread because we
# copy_context() the calling context into the worker before starting
# it. This is the only Python construct that propagates across both
# the thread boundary AND the asyncio.run sub-loop.
ACTIVE_GOAL: contextvars.ContextVar[str] = contextvars.ContextVar(
    "active_goal", default="")
ACTIVE_TOOL: contextvars.ContextVar[str] = contextvars.ContextVar(
    "active_tool", default="")


@dataclass
class ExecutionResult:
    ok: bool
    result: dict
    replayed: bool = False
    status: str = "executed"   # executed | failed | timeout_unresolved
    error: str | None = None
    action_id: str = ""
    cost_usd: float = 0.0
    tokens: int = 0


class Executor:
    def __init__(self, store, budget: "BudgetLedger", settings):
        self.store = store
        self.budget = budget
        self.settings = settings
        self._handlers: dict[str, callable] = {}
        self._cost_model: dict[str, float] = {}

    def bind(self, tool_name: str, handler, est_cost_usd: float = 0.0):
        self._handlers[tool_name] = handler
        self._cost_model[tool_name] = est_cost_usd

    def execute(self, goal: dict, tool_name: str, tool_args: dict,
                decision: PolicyDecision,
                timeout_s: float = 120.0) -> ExecutionResult:
        ahash = args_hash(tool_name, tool_args)
        key = idempotency_key(goal["id"], ahash)

        existing = self.store.one(
            "SELECT * FROM action_attempts WHERE idempotency_key=?", (key,))
        if existing and existing["status"] in ("executed", "failed"):
            # Idempotent replay — return the stored outcome verbatim.
            import json
            stored = json.loads(existing["result_json"] or "null") \
                if existing["result_json"] else {}
            return ExecutionResult(
                ok=existing["status"] == "executed",
                result=stored,
                replayed=True, status=existing["status"],
                error=existing["error"], action_id=existing["id"])

        if existing is None:
            aid = new_id("act")
            self.store.insert("action_attempts", {
                "id": aid, "goal_id": goal["id"], "idempotency_key": key,
                "tool_name": tool_name, "tool_version": "1",
                "args_canonical_json": canonical_json(tool_args),
                "args_hash": ahash,
                "effective_tier": decision.effective_tier,
                "policy_reasons_json": canonical_json(decision.reasons),
                "status": "pending", "created_at": iso(),
            })
            res_row = {"estimated_usd":
                       self._cost_model.get(tool_name, 0.0)}
        else:
            # prior attempt exists in pending/timeout_unresolved: reconcile
            aid = existing["id"]
            res_row = {"estimated_usd":
                       self._cost_model.get(tool_name, 0.0)}

        reservation = self.budget.reserve(
            goal, kind="action", est_usd=res_row["estimated_usd"],
            ref_id=aid)

        handler = self._handlers.get(tool_name)
        if handler is None:
            self.budget.release(reservation["id"])
            self.store.execute(
                "UPDATE action_attempts SET status='failed', "
                "error=? WHERE id=?",
                (f"no handler bound for {tool_name!r}", aid))
            return ExecutionResult(False, {}, False, "failed",
                                   f"no handler bound for {tool_name!r}",
                                   aid)

        try:
            goal_token = ACTIVE_GOAL.set(goal["id"])
            tool_token = ACTIVE_TOOL.set(tool_name)
            try:
                raw = _run_handler(handler, tool_args, timeout_s)
            except TimeoutError:
                # Timeout ≠ failure: leave for reconciliation.
                self.store.execute(
                    "UPDATE action_attempts SET status='timeout_unresolved' "
                    "WHERE id=?", (aid,))
                return ExecutionResult(False, {}, False,
                                       "timeout_unresolved",
                                       f"timed out after {timeout_s}s; "
                                       "outcome unresolved; needs "
                                       "reconciliation", aid)
            except Exception as e:  # noqa: BLE001 - executor boundary
                self.budget.reconcile(reservation["id"], 0.0)
                self.store.execute(
                    "UPDATE action_attempts SET status='failed', error=?, "
                    "actual_cost_usd=0, completed_at=? WHERE id=?",
                    (str(e)[:2000], iso(), aid))
                return ExecutionResult(False, {}, False, "failed", str(e), aid)
        finally:
            ACTIVE_GOAL.reset(goal_token)
            ACTIVE_TOOL.reset(tool_token)

        cost, tokens = _extract_cost(raw)
        self.budget.reconcile(reservation["id"], cost, tokens)
        self.store.execute(
            "UPDATE action_attempts SET status=?, result_json=?, "
            "actual_cost_usd=?, tokens_used=?, completed_at=? WHERE id=?",
            ("executed", canonical_json(raw), round(cost, 6), int(tokens),
             iso(), aid))
        return ExecutionResult(True, raw or {}, False, "executed", None,
                               aid, cost, tokens)


def _is_coroutine_fn(fn) -> bool:
    import inspect
    return inspect.iscoroutinefunction(fn)


def _run_handler(handler, tool_args, timeout_s):
    """Run a handler (sync or async) with the calling thread's
    ContextVars visible inside it. Sync handlers run in this thread
    (the context is already active). Async handlers run in a worker
    thread that copies the calling context via copy_context() — this
    is the only Python construct that propagates ContextVars across
    both a thread boundary AND a fresh asyncio.run sub-loop."""
    if _is_coroutine_fn(handler):
        coro = handler(**tool_args)
        return _run_async_with_timeout(coro, timeout_s)
    return handler(**tool_args)


def _run_async_with_timeout(coro, timeout_s):
    """Run an async coroutine with a hard wall-clock timeout. The
    worker thread is given a copy of the caller's Context so context
    vars set in execute() (ACTIVE_GOAL, ACTIVE_TOOL) are visible
    inside the handler."""
    import asyncio as _asyncio
    import threading

    ctx = contextvars.copy_context()
    result = {}
    error = {}

    def runner():
        try:
            result["value"] = ctx.run(_asyncio.run, coro)
        except BaseException as e:                # noqa: BLE001
            error["exc"] = e

    t = threading.Thread(target=runner, daemon=True)
    t.start()
    t.join(timeout=timeout_s)
    if t.is_alive():
        raise TimeoutError(f"timed out after {timeout_s}s")
    if "exc" in error:
        raise error["exc"]
    return result.get("value")


def _extract_cost(raw) -> tuple[float, int]:
    if isinstance(raw, dict):
        meta = raw.get("_meta") or {}
        return float(meta.get("cost_usd", 0.0)), \
            int(meta.get("tokens", 0))
    return 0.0, 0

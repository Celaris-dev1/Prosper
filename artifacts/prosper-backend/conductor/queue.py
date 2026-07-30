"""
Build Queue — Prosper 3.0  (Parallel Builds + Security Gate)
=============================================================
Phase 4 upgrades:
  - Parallel builds for independent units (no shared deps)
  - Security gate: units with SECURITY_FAILS are quarantined, not just flagged
  - Enhanced event emission with security metrics
  - max_parallel env knob (PROSPER_CONDUCTOR_PARALLEL, default 3)

CC0 Merge (Game Conductor):
  - BuildQueue.drive() becomes async to support async UnitBuilder.build()
  - Uses asyncio.gather for true parallel execution of independent units
  - Adds research_hook: before building first unit, calls MCP web research
    from game_conductor to inject mechanic research into first system prompt
  - MAX_PARALLEL stays at 3 (matching 3 subagents per CC instance)
"""
from __future__ import annotations

import asyncio
import os
import threading
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Dict, List, Optional, Set

from .builder import UnitBuilder
from .gate import Gate
from .models import (
    BuildEvent, ProjectPlan, Unit, UnitBuildResult, UnitState,
)
from .registry import ContractRegistry
from .state import Store

MAX_PARALLEL = int(os.getenv("PROSPER_CONDUCTOR_PARALLEL", "3"))
UNIT_TIMEOUT_S = float(os.getenv("PROSPER_UNIT_TIMEOUT_S", "900"))


@dataclass
class BuildQueue:
    plan:           ProjectPlan
    store:          Store
    registry:       ContractRegistry
    builder:        UnitBuilder
    gate:           Gate
    workspace_root: Path
    _lock:          threading.Lock = field(default_factory=threading.Lock, repr=False)

    def next_ready(self) -> Optional[Unit]:
        """Return the next unit whose all deps are APPROVED, or None."""
        states = self.store.all_unit_states(self.plan.spec.id)
        by_id  = {u.id: u for u in self.plan.units}

        for u in self.plan.topo_order():
            current = states.get(u.id, UnitState.PENDING)
            if current not in (UnitState.PENDING, UnitState.READY):
                continue
            if not all(states.get(d) == UnitState.APPROVED for d in u.depends_on):
                continue

            blocking = self.store.open_change_requests(self.plan.spec.id)
            if any(
                by_id.get(req.requested_by) and req.contract_id in u.contracts_in
                for _, req in blocking
            ):
                self.store.set_unit_state(self.plan.spec.id, u.id, UnitState.BLOCKED)
                continue

            if current == UnitState.PENDING:
                self.store.set_unit_state(self.plan.spec.id, u.id, UnitState.READY)
            return u
        return None

    def ready_batch(self) -> List[Unit]:
        """Return all units that can be built in parallel right now."""
        states = self.store.all_unit_states(self.plan.spec.id)
        by_id  = {u.id: u for u in self.plan.units}
        batch  = []

        for u in self.plan.topo_order():
            current = states.get(u.id, UnitState.PENDING)
            if current not in (UnitState.PENDING, UnitState.READY):
                continue
            if not all(states.get(d) == UnitState.APPROVED for d in u.depends_on):
                continue

            blocking = self.store.open_change_requests(self.plan.spec.id)
            if any(
                by_id.get(req.requested_by) and req.contract_id in u.contracts_in
                for _, req in blocking
            ):
                continue

            if current == UnitState.PENDING:
                self.store.set_unit_state(self.plan.spec.id, u.id, UnitState.READY)
            batch.append(u)

            if len(batch) >= MAX_PARALLEL:
                break

        return batch

    async def drive(
        self,
        max_units: Optional[int] = None,
        on_event: Optional[Callable[[BuildEvent], None]] = None,
        parallel: bool = True,
    ) -> List[UnitBuildResult]:
        """
        Drive the build queue to completion.
        When parallel=True (default), builds independent units concurrently.
        """
        results: List[UnitBuildResult] = []
        built   = 0
        research_done = False

        while True:
            if max_units is not None and built >= max_units:
                break

            # Auto-recover stale BUILDING units
            stale = self.store.reset_stale_units(self.plan.spec.id, max_age_minutes=30)
            if stale:
                self.store.append_event(BuildEvent(
                    project_id=self.plan.spec.id, unit_id=None,
                    kind="queue.stale_reset", payload={"units": stale}))

            if parallel and MAX_PARALLEL > 1:
                batch = self.ready_batch()
            else:
                unit = self.next_ready()
                batch = [unit] if unit else []

            if not batch:
                break

            # Research hook: before building the first unit of the job,
            # call MCP web research for game mechanics (best-effort)
            if not research_done and batch:
                await self._research_hook(batch[0])
                research_done = True

            if len(batch) == 1 or not parallel:
                result = await self._build_one(batch[0], on_event)
                results.append(result)
                built += 1
                if not self._should_continue(result):
                    break
            else:
                # Parallel build with asyncio.gather
                batch_results = await self._build_parallel(batch, on_event)
                results.extend(batch_results)
                built += len(batch_results)
                # Stop if any unit failed the gate and auto_approve is off
                if not self.gate.auto_approve:
                    for r in batch_results:
                        if not self._should_continue(r):
                            return results

        return results

    def _should_continue(self, result: UnitBuildResult) -> bool:
        """Return False if we should halt the queue after this result."""
        if result.state in (UnitState.REJECTED, UnitState.FAILED):
            return self.gate.auto_approve
        return True

    async def _research_hook(self, first_unit: Unit) -> None:
        """
        Before building the first unit, call MCP web research for game mechanics.
        Best-effort: if MCP not connected, skip silently.
        """
        try:
            from core.mcp_tool_bridge import search_web
            from core.mcp_registry import get_registry
            registry = get_registry()
            if registry.is_connected("fetch"):
                # Extract genre/platform from unit if it's a GameSystemUnit
                genre = getattr(first_unit, "genre", "shooter")
                platform = getattr(first_unit, "platform", "phaser+js")
                mechanic_ref = await search_web(
                    f"{genre} {platform} game mechanics implementation patterns"
                )
                # Store in unit notes for injection into build prompt
                first_unit.notes = (first_unit.notes or "") + f"\n\nMECHANIC_RESEARCH:\n{mechanic_ref[:2000]}"
        except Exception:
            pass  # research is best-effort

    async def _build_parallel(
        self,
        units: List[Unit],
        on_event: Optional[Callable[[BuildEvent], None]],
    ) -> List[UnitBuildResult]:
        """Build multiple independent units concurrently using asyncio.gather."""
        tasks = [self._build_one(u, on_event) for u in units]
        results = await asyncio.gather(*tasks, return_exceptions=True)

        batch_results = []
        for i, result in enumerate(results):
            if isinstance(result, Exception):
                u = units[i]
                pid = self.plan.spec.id
                self.store.set_unit_state(pid, u.id, UnitState.FAILED)
                batch_results.append(UnitBuildResult(
                    unit_id=u.id,
                    state=UnitState.FAILED,
                    notes=f"parallel build exception: {result}",
                ))
            else:
                batch_results.append(result)
        return batch_results

    async def _build_one(
        self,
        unit: Unit,
        on_event: Optional[Callable[[BuildEvent], None]],
    ) -> UnitBuildResult:
        pid = self.plan.spec.id

        def emit(event_kind: str, **payload):
            ev = BuildEvent(project_id=pid, unit_id=unit.id, kind=event_kind, payload=payload)
            with self._lock:
                self.store.append_event(ev)
            if on_event:
                on_event(ev)

        emit("unit.start", title=unit.title, unit_kind=unit.kind.value)
        self.store.set_unit_state(pid, unit.id, UnitState.BUILDING)

        try:
            result = await asyncio.wait_for(
                self.builder.build(self.plan, unit, self.registry, self.workspace_root),
                timeout=UNIT_TIMEOUT_S,
            )
        except Exception as e:
            emit("unit.failed", error=str(e))
            self.store.set_unit_state(pid, unit.id, UnitState.FAILED)
            return UnitBuildResult(
                unit_id=unit.id,
                state=UnitState.FAILED,
                notes=f"builder raised: {e}",
            )

        # ── Security quarantine check ───────────────────────
        notes = getattr(result, "notes", "") or ""
        if "SECURITY_FAILS:" in notes:
            failed_checks = notes.split("SECURITY_FAILS:")[1].split(" ")[0].split(",")
            strict = os.getenv("PROSPER_SECURITY_STRICT", "0") == "1"
            hard = ["no_hardcoded_secrets", "no_raw_sql_interpolation"]
            is_hard = any(h in ",".join(failed_checks) for h in hard)

            if is_hard or strict:
                # Hard fail → quarantine regardless of auto_approve
                emit("unit.security_fail", failed_checks=failed_checks, notes=notes)
                self.store.set_unit_state(pid, unit.id, UnitState.AWAITING_REVIEW)
                emit("unit.quarantined", reason="security checklist failures")
                result.state = UnitState.AWAITING_REVIEW
                return result
            else:
                # Soft fail → warn, proceed to normal gate
                emit("unit.security_soft_fail", failed_checks=failed_checks, notes=notes)
                notes = notes.replace("SECURITY_FAILS:", "SECURITY_SOFT_WARN:")

        # ── Contract change requests ────────────────────────
        for ccr in result.contract_change_requests:
            ccr_id = self.store.file_change_request(pid, unit.id, ccr)
            emit(
                "unit.contract_change_request",
                ccr_id=ccr_id,
                contract=ccr.contract_id,
                reason=ccr.reason,
            )

        emit(
            "unit.built",
            files_changed=result.files_changed,
            test_summary=result.test_summary,
            change_requests=len(result.contract_change_requests),
            security_notes=notes,
        )

        self.store.set_unit_state(pid, unit.id, UnitState.AWAITING_REVIEW)
        approved = self.gate.review(self.plan, unit, result)
        new_state = UnitState.APPROVED if approved else UnitState.REJECTED
        self.store.set_unit_state(pid, unit.id, new_state)
        emit("unit.review", approved=approved)
        result.state = new_state
        return result

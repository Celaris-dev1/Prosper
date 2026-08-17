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
import re
import threading
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Dict, List, Optional, Set

from .builder import UnitBuilder
from .gate import Gate
from .models import (
    BuildEvent, ProjectPlan, Unit, UnitBuildResult, UnitKind, UnitState,
)
from .registry import ContractRegistry
from .state import Store
from .state_machine import transition
from .verification_record import VerificationRecord

MAX_PARALLEL = int(os.getenv("PROSPER_CONDUCTOR_PARALLEL", "3"))
UNIT_TIMEOUT_S = float(os.getenv("PROSPER_UNIT_TIMEOUT_S", "900"))
# BUG-019: bounded retry for units that FAIL from transient provider causes
# (network drop, 429 quota, breaker-open, empty/truncated response). These are
# NOT genuine unit defects: a failed run should retry, not permanently halt the
# build. Cap retries per unit to avoid infinite loop on a persistent outage.
RETRY_TRANSIENT_CAP = int(os.getenv("PROSPER_UNIT_RETRY_CAP", "3"))


@dataclass
class BuildQueue:
    plan:           ProjectPlan
    store:          Store
    registry:       ContractRegistry
    builder:        UnitBuilder
    gate:           Gate
    workspace_root: Path
    _lock:          threading.Lock = field(default_factory=threading.Lock, repr=False)
    # Per-unit retry counter for transient FAILED recovery (BUG-019).
    _retries:       Dict[str, int] = field(default_factory=dict, repr=False)

    def next_ready(self) -> Optional[Unit]:
        """Return the next unit whose all deps are APPROVED, or None."""
        states = self.store.all_unit_states(self.plan.spec.id)
        by_id  = {u.id: u for u in self.plan.units}

        for u in self.plan.topo_order():
            current = states.get(u.id, UnitState.PENDING)
            if current not in (UnitState.PENDING, UnitState.READY):
                continue
            if not all(self._dep_satisfied(states, d) for d in u.depends_on):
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

    def _dep_satisfied(self, states: Dict[str, UnitState], dep_id: str) -> bool:
        """True when a dependency no longer blocks downstream dispatch.

        APPROVED always satisfies. A hard-parked FRONTEND/UI unit in
        AWAITING_REVIEW also satisfies (BUG-021): the merger's fallback-boot
        guard produces a runnable game from the approved core_gameplay regardless
        of a parked polish unit, so it must not stall an otherwise-finished
        build (e.g. integration_pass waiting on a parked ui_system forever).
        """
        st = states.get(dep_id)
        if st == UnitState.APPROVED:
            return True
        if st == UnitState.AWAITING_REVIEW:
            dep = next((x for x in self.plan.units if x.id == dep_id), None)
            if dep is not None and getattr(dep, "kind", None) == UnitKind.FRONTEND:
                return True
        return False

    def _persist_regen_evidence(self, project_id, unit_id, gate, verdict, detail) -> None:
        """#7: persist per-unit park evidence to <project>/regen-evidence.json so a
        REPLAY regenerates WITH the exact failure embedded (same file the builder
        reads into its build prompt). Called when a unit parks (verification
        incomplete / security quarantine / reject). Pure advisory — never raises.
        """
        import json as _json
        try:
            ev_path = self.workspace_root / "projects" / project_id / "regen-evidence.json"
            ev_path.parent.mkdir(parents=True, exist_ok=True)
            merged = {}
            try:
                if ev_path.exists():
                    merged = _json.loads(ev_path.read_text(encoding="utf-8"))
            except Exception:
                merged = {}
            latest = {"gate": gate, "verdict": verdict, "detail": str(detail)[:1200],
                      "unit": unit_id}
            merged["latest"] = latest
            merged["history"] = (merged.get("history") or [])[-9:] + [latest]
            ev_path.write_text(_json.dumps(merged, indent=2), encoding="utf-8")
            print(f"[conductor] #7 per-unit regen-evidence persisted for {unit_id} ({gate}/{verdict})")
        except Exception as _e:
            print(f"[conductor] #7 queue regen-evidence skipped for {unit_id}: {_e}")

    def ready_batch(self) -> List[Unit]:
        """Return all units that can be built in parallel right now."""
        states = self.store.all_unit_states(self.plan.spec.id)
        by_id  = {u.id: u for u in self.plan.units}
        batch  = []

        for u in self.plan.topo_order():
            current = states.get(u.id, UnitState.PENDING)
            if current not in (UnitState.PENDING, UnitState.READY):
                continue
            if not all(self._dep_satisfied(states, d) for d in u.depends_on):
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
        on_event: Optional[Callable[[BuildEvent], None]] = None,
        parallel: bool = True,
    ) -> List[UnitBuildResult]:
        """
        Drive the build queue to completion.
        When parallel=True (default), builds independent units concurrently.
        The whole unit graph builds — no ceiling caps the pipeline.
        """
        results: List[UnitBuildResult] = []
        research_done = False

        while True:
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
                if not self._should_continue(result):
                    break
            else:
                # Parallel build with asyncio.gather
                batch_results = await self._build_parallel(batch, on_event)
                results.extend(batch_results)
                # Stop if any unit failed the gate
                for r in batch_results:
                    if not self._should_continue(r):
                        return results

        return results

    def _should_continue(self, result: UnitBuildResult) -> bool:
        """
        Return False only when the queue genuinely cannot proceed.

        A REJECTED unit is a human veto — halt so the operator can decide.
        A FAILED unit from a TRANSIENT provider cause (network drop, 429 quota,
        breaker-open, empty/truncated response) is retried (BUG-019): re-mark it
        PENDING so the next loop iteration rebuilds it, bounded by RETRY_CAP —
        a transient quota blip must not permanently sink the build.
        A FAILED unit from a NON-transient cause (genuine unit defect, exhausted
        L1 patch budget) is a hard halt.
        A parked / AWAITING_REVIEW unit does NOT halt: a parked ROOT used to
        stall every dependent, so independent subtrees keep building.
        """
        if result.state == UnitState.REJECTED:
            print(
                f"[conductor] queue halting after {result.unit_id} "
                f"({result.state}); operator or recovery needed"
            )
            return False
        if result.state == UnitState.FAILED:
            if self._is_transient_failure(result):
                attempts = self._retries.get(result.unit_id, 0) + 1
                if attempts <= RETRY_TRANSIENT_CAP:
                    self._retries[result.unit_id] = attempts
                    # Re-arm the unit for a fresh build attempt.
                    self.store.set_unit_state(
                        self.plan.spec.id, result.unit_id, UnitState.PENDING
                    )
                    print(
                        f"[conductor] transient fail on {result.unit_id}, "
                        f"retry {attempts}/{RETRY_TRANSIENT_CAP} (BUG-019)"
                    )
                    # Backoff before re-attempting so a provider outage (Fireworks
                    # blip / Gemini 429 / Groq 413) can heal instead of being
                    # immediately re-hit. Exponential, bounded, configurable via
                    # PROSPER_UNIT_RETRY_BACKOFF_SEC (0 to disable). This is the
                    # between-unit-attempt backoff; the within-call provider
                    # retries already use retry_with_backoff.
                    #
                    # Base is 30s so the first wait clearances the per-provider
                    # circuit breaker's recovery_timeout (also 30s in retry.py).
                    # Without that, retries re-check a still-open breaker and the
                    # loop exhausts without ever catching a healed provider — the
                    # "network problems" case never actually retries into a
                    # recovered window.
                    _base = float(
                        os.getenv("PROSPER_UNIT_RETRY_BACKOFF_SEC", "30.0")
                    )
                    if _base > 0:
                        _sleep = min(_base * (2 ** (attempts - 1)), 120.0)
                        print(
                            f"[conductor] retry backoff {_sleep:.1f}s before "
                            f"re-attempting {result.unit_id}"
                        )
                        try:
                            import time as _time
                            _time.sleep(_sleep)
                        except Exception:
                            pass
                    return True
                print(
                    f"[conductor] transient fail on {result.unit_id} exhausted "
                    f"{RETRY_TRANSIENT_CAP} retries — halting"
                )
                return False
            print(
                f"[conductor] queue halting after {result.unit_id} "
                f"({result.state}); operator or recovery needed"
            )
            return False
        return True

    @staticmethod
    def _is_transient_failure(result: UnitBuildResult) -> bool:
        """True when the failure is a transient provider/network cause that a
        retry can overcome — NOT a genuine unit defect. (BUG-019)"""
        notes = result.notes or ""
        low = notes.lower()
        markers = (
            "circuit breaker", "breaker open", "429", "413", "quota", "too many requests",
            "rate limit", "payload too large", "too large", "timed out", "timeout",
            "connection", "unreachable", "network", "empty body", "empty content",
            "no choices", "no content", "zero file", "malformed", "cut off",
            "terminator", "transient", "temporarily", "unavailable", "retry",
            "silent hang", "no response", "hung",
            "no providers", "all providers", "0 file blocks", "zero complete files",
            "end of response", "non-json", "non-compliant", "file blocks",
            "format non", "no files",
        )
        return any(m in low for m in markers)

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
                failed_result = UnitBuildResult(
                    unit_id=u.id,
                    state=UnitState.FAILED,
                    notes=f"parallel build exception: {result}",
                )
                transition(failed_result, UnitState.FAILED)
                batch_results.append(failed_result)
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

            # Backend-only checks that CANNOT apply to a unit with no server
            # surface. A pure client (Phaser/JS/TS/DOM) unit with no Python or
            # SQL files has no SQL to interpolate and no endpoints to auth — the
            # scanner flags them regardless of kind, so treat them as SOFT
            # warnings for client-only trees instead of a hard quarantine that
            # stalls the whole DAG. (BUG-015.)
            produced = [getattr(f, "path", f) if not isinstance(f, str) else f
                        for f in (getattr(result, "files_changed", None) or [])]
            produced_s = " ".join(str(p) for p in produced).lower()
            has_backend_surface = bool(re.search(r"\.(py|sql)$", produced_s))
            if not has_backend_surface:
                # Client-only unit: SQL/endpoint checks are N/A.
                failed_checks = [c for c in failed_checks
                                 if c not in ("no_raw_sql_interpolation",)]

            hard = ["no_hardcoded_secrets", "no_raw_sql_interpolation"]
            is_hard = any(h in ",".join(failed_checks) for h in hard)

            if is_hard or strict:
                # Hard fail → quarantine regardless of auto_approve
                emit("unit.security_fail", failed_checks=failed_checks, notes=notes)
                self.store.set_unit_state(pid, unit.id, UnitState.AWAITING_REVIEW)
                emit("unit.quarantined", reason="security checklist failures")
                transition(result, UnitState.AWAITING_REVIEW)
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
        decision = self.gate.review(self.plan, unit, result)
        tier = getattr(unit, "tier", 1) or getattr(result, "tier", 1)
        record = getattr(result, "verification_record", None)

        # The gate returns True (approve), False (reject), or None (park).
        # Parked units stay in AWAITING_REVIEW for an operator via the UI —
        # they are NOT auto-approved, so unverified code never gets blessed.
        if decision is None:
            self.store.set_unit_state(pid, unit.id, UnitState.AWAITING_REVIEW)
            emit("unit.review", approved=False, parked=True, reason="verification_incomplete")
            # #7: persist the per-unit failure evidence so a REPLAY regenerates
            # WITH the exact gate/verification failure embedded (the gate parks a
            # unit precisely when verification is incomplete/failed — the most
            # important unit to replay-with-context). Notes carry the failing
            # L1/L2/security checks + liveness defects.
            self._persist_regen_evidence(
                pid, unit.id,
                "unit-gate", "parked",
                getattr(result, "notes", "") or "verification incomplete",
            )
            return result

        # A soft-park auto-approval (gate returned True because L1 passed but
        # verification was only incomplete by an advisory coverage gap) is
        # recorded as an audit event so it's visible in the console/status.
        # A soft-park auto-approval (gate auto-approved because L1 passed but
        # verification was only incomplete by an advisory coverage gap) is
        # recorded as an audit event so it's visible in status/console.
        soft_reason = getattr(self.gate, "last_park_reason", None) or ""
        if decision is True and soft_reason == "soft":
            emit(
                "unit.auto_approved",
                reason="soft_park",
                detail=(
                    "L1 passed; verification incomplete only by advisory "
                    "coverage gap (no test file / unsupported sandbox). "
                    "Auto-approved in background mode so the DAG can continue."
                ),
            )

        if decision:
            new_state = UnitState.APPROVED
        else:
            new_state = UnitState.REJECTED
        self.store.set_unit_state(pid, unit.id, new_state)
        emit("unit.review", approved=decision)
        # A genuine approval (interactive operator "a" or explicit auto_approve)
        # is the human override that lets APPROVED pass the verification guards.
        transition(
            result,
            new_state,
            record=record,
            tier=tier,
            human_override=decision,
        )
        return result

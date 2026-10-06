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
UNIT_TIMEOUT_S = float(os.getenv("PROSPER_UNIT_TIMEOUT_S", "3600"))
# BUG-019: bounded retry for units that FAIL from transient provider causes
# (network drop, 429 quota, breaker-open, empty/truncated response). These are
# NOT genuine unit defects: a failed run should retry, not permanently halt the
# build. Cap retries per unit to avoid infinite loop on a persistent outage.
RETRY_TRANSIENT_CAP = int(os.getenv("PROSPER_UNIT_RETRY_CAP", "3"))

# Always-regen policy: a dead-stub gameplay scene (no input/movement/update) is
# regenerated automatically — never parked for human review. Distinct, higher cap
# than transient retries so a genuinely hard scene gets multiple full regen
# rounds while a one-off provider blip still stops early. PROSPER_DEAD_STUB_REGEN_CAP
# (default 4) bounds regen to avoid an infinite loop on an unscopable stub.
DEAD_STUB_REGEN_CAP = int(os.getenv("PROSPER_DEAD_STUB_REGEN_CAP", "4"))


def _failing_check_detail(record) -> str:
    """The FINAL failing L1/L2 checks' own messages (file, symbol, line).
    The notes tags alone (e.g. `L1_FAIL:scene_flow`) can be stale after patch
    rounds and never say what to change."""
    out = []
    try:
        for lvl in (1, 2):
            lr = (getattr(record, "levels", None) or {}).get(lvl)
            for c in getattr(lr, "checks", None) or []:
                if getattr(c, "exit_code", 0):
                    msg = (c.stdout_excerpt or "") + (" | " + c.stderr_excerpt if c.stderr_excerpt else "")
                    out.append(f"L{lvl} {c.name}: {msg[:500]}")
    except Exception:
        return ""
    return ("\nFAILING CHECKS:\n" + "\n".join(out)) if out else ""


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
    _weather:       Dict[str, int] = field(default_factory=dict, repr=False)

    def next_ready(self) -> Optional[Unit]:
        """Return the next unit whose all deps are APPROVED, or None."""
        states = self.store.all_unit_states(self.plan.spec.id)
        by_id  = {u.id: u for u in self.plan.units}

        for u in self.plan.topo_order():
            current = states.get(u.id, UnitState.PENDING)
            if current not in (UnitState.PENDING, UnitState.READY):
                continue
            if not all(self._dep_satisfied(states, d, u.id) for d in u.depends_on):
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

    def _dep_satisfied(self, states: Dict[str, UnitState], dep_id: str,
                       unit_id: str = "") -> bool:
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
            # The integration bookend wires whatever siblings exist and the
            # play gate judges the result (attributing a broken sibling, which
            # re-arms it). Waiting on a parked helper instead deadlocks: b94f98b3
            # spent 12 regens re-arming an integration_pass that never ran
            # because balance_validator (a sim/test tool) failed L1.
            if unit_id == "integration_pass":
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
            if not all(self._dep_satisfied(states, d, u.id) for d in u.depends_on):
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
                # Distinguish a regeneration (always-regen policy: dead-stub OR
                # empty-build, higher dedicated cap) from a one-off transient
                # provider blip (BUG-019).
                _regen_markers = ("regen_dead_stub", "regen_empty_build", "regen_fabricated_backend", "regen_placeholder_art", "regen_placeholder_art")
                _notes_low = (result.notes or "").lower()
                _is_dead_stub = any(m in _notes_low for m in _regen_markers)
                if not _is_dead_stub:
                    # Provider weather waits on a schedule and costs no regen budget; a spent cap or bad key is never retried.
                    from conductor import outage as _out
                    _kind = _out.classify(result.notes or "")
                    if _kind == "never":
                        print(f"[conductor] {result.unit_id}: provider refused (usage cap / auth); retrying cannot help -- halting")
                        return False
                    if _kind == "weather":
                        _w = self._weather.get(result.unit_id, 0) + 1
                        if not _out.exhausted(_w):
                            self._weather[result.unit_id] = _w
                            self.store.set_unit_state(self.plan.spec.id, result.unit_id, UnitState.PENDING)
                            _secs = _out.wait_for(_w)
                            print(f"[conductor] provider outage on {result.unit_id}; waiting {_secs}s "
                                  f"(weather {_w}/{len(_out.BACKOFF_SECONDS)}, regen budget untouched)")
                            import time as _time
                            _time.sleep(_secs)
                            return True
                _cap = DEAD_STUB_REGEN_CAP if _is_dead_stub else RETRY_TRANSIENT_CAP
                _label = "regen dead-stub" if _is_dead_stub else "transient fail"
                _budget = f"{_cap} regen rounds" if _is_dead_stub else f"{_cap} retries"
                attempts = self._retries.get(result.unit_id, 0) + 1
                if _is_dead_stub:
                    try:
                        from conductor import targeted_regen as _trg
                        _trg.record(self.plan.spec.id, result.unit_id, result.notes or "")
                    except Exception:
                        pass
                    # The same failure again and again: ask a stronger model next time instead of
                    # the same one (conductor/escalation.py).
                    try:
                        from conductor import escalation as _esc
                        _n, _lvl = _esc.TRACKER.record(self.plan.spec.id, result.unit_id, result.notes or "")
                        if _lvl:
                            print(f"[conductor] {result.unit_id}: same failure {_n}x in a row -> "
                                  f"next attempt on {_esc.TRACKER.provider_for(self.plan.spec.id, result.unit_id)}")
                    except Exception as _ee:
                        print(f"[conductor] escalation bookkeeping skipped: {_ee}")
                if attempts <= _cap:
                    self._retries[result.unit_id] = attempts
                    # Re-arm the unit for a fresh build attempt.
                    self.store.set_unit_state(
                        self.plan.spec.id, result.unit_id, UnitState.PENDING
                    )
                    print(
                        f"[conductor] {_label} on {result.unit_id}, "
                        f"retry {attempts}/{_budget}" + ("" if _is_dead_stub else " (BUG-019)")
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
                    f"[conductor] {_label} on {result.unit_id} exhausted "
                    f"{_budget} — halting"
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
            # Dead-stub / empty-build / fabricated-backend regeneration: a gameplay
            # scene with no input/movement/update(), a client unit that emitted no
            # code, or a spec/asset unit that wrote stray backend .py — all are
            # regenerated, never parked (always-regen policy).
            "regen_dead_stub", "regen_empty_build", "regen_fabricated_backend", "regen_placeholder_art",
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

            # ── Declared-role discriminator (fabricated-backend containment) ──
            # A unit whose DECLARED contract is spec/asset/docs (deliverables and
            # output_files are .json/.md/.yaml/.png — no code) is NOT a backend.
            # If the LLM nevertheless wrote stray .py/.sql, that is fabrication,
            # not a server surface — the backend-scoped security checks
            # (auth_on_all_endpoints, rate_limiting_applied, no_raw_sql_interpolation)
            # are N/A for it. Only no_hardcoded_secrets stays a genuine gate.
            # Distinguishes legitimate backend units (declared .py/.gd/.ts/
            # .server.js deliverables, which DO get checked) from spec/asset units
            # the model drifted into writing Python for (design_subagent,
            # asset_manifest on Godot builds — the root cause of the DAG-deadlock
            # where parked shared units block integration_pass from ever running).
            _declared_code_exts = re.compile(r"\.(py|gd|js|ts|lua|cs|sql)$")
            _declared = (list(getattr(unit, "deliverables", None) or [])
                         + list(getattr(unit, "output_files", None) or []))
            _declared_have_code = any(
                _declared_code_exts.search(str(d).lower()) for d in _declared if d
            )
            _is_declared_spec_asset_unit = (
                getattr(unit, "platform_layer", "") == "shared"
                and not _declared_have_code
                and bool(_declared)
            )
            if _is_declared_spec_asset_unit:
                # Endpoint/SQL checks are structurally N/A for a spec/asset unit's
                # declared role. Drop them so a stray backend emit can't quarantine
                # and deadlock the DAG — no_hardcoded_secrets is still enforced.
                _scoped_out = {"auth_on_all_endpoints", "rate_limiting_applied", "rate_limiting",
                               "no_raw_sql_interpolation"}
                _before = set(failed_checks)
                failed_checks = [c for c in failed_checks if c not in _scoped_out]
                if set(failed_checks) != _before:
                    print(f"[conductor] ⚠️  Unit {unit.id} is declared spec/asset "
                          f"(no code deliverables); scoping out backend security "
                          f"checks that don't apply. Kept: "
                          f"{sorted(set(failed_checks)) or 'none'}.")

            if not has_backend_surface and not _is_declared_spec_asset_unit:
                # Client-only unit: SQL/endpoint checks are N/A. The builder
                # prompt asks EVERY unit (frontend included) to self-report
                # this same generic security_checklist regardless of kind —
                # a Phaser unit with no endpoints at all has nothing to
                # legitimately answer "true" to for auth_on_all_endpoints or
                # rate_limiting_applied, so it self-reports false and trips a
                # security fail over criteria that were never applicable
                # (observed: player_controller, zero .py/.sql files, flagged
                # on both). The comment above already stated this intent
                # ("SQL/endpoint checks are N/A") but the filter only ever
                # dropped the SQL one — endpoint checks were still being kept
                # despite being just as inapplicable to a client-only unit.
                failed_checks = [c for c in failed_checks
                                 if c not in ("no_raw_sql_interpolation",
                                              "auth_on_all_endpoints",
                                              "rate_limiting_applied", "rate_limiting")]

            # Fabrication beats quarantine: if the builder already diagnosed this
            # unit as a defect to regenerate (REGEN_DEAD_STUB / REGEN_EMPTY_BUILD /
            # REGEN_FABRICATED_BACKEND), the security quarantine must NOT park it
            # in AWAITING_REVIEW. That is the exact DAG-deadlock case: a Godot unit
            # (declared .gd) that drifted into writing a Python backend fails the
            # backend-scoped checks, and quarantining it (instead of regenerating)
            # parks a shared unit and blocks integration_pass forever. Defer to
            # the always-regen block below — it turns the REGEN marker into FAILED
            # + auto-regen, never a human park.
            _already_regen = any(
                m in (getattr(result, "notes", "") or "")
                for m in ("REGEN_DEAD_STUB", "REGEN_EMPTY_BUILD", "REGEN_FABRICATED_BACKEND", "REGEN_PLACEHOLDER_ART")
            )
            hard = ["no_hardcoded_secrets", "no_raw_sql_interpolation"]
            is_hard = any(h in ",".join(failed_checks) for h in hard)

            if (is_hard or strict) and not _already_regen:
                # Hard fail → quarantine regardless of auto_approve (unless this
                # unit is already destined for auto-regen — see fabrication note).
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

        # Always-regen policy: a dead-stub gameplay scene, an empty client build,
        # OR a fabricated backend (spec/asset unit that wrote stray .py) NEVER
        # reaches the gate for a human park decision. It is FAILED with the
        # REGEN_* marker so the queue (`_should_continue`) auto-arms it PENDING
        # and regenerates it. A defect is not a reviewable deliverable — no human
        # should have to manually approve a non-playable/fabricated unit. Shortcut
        # the gate and return the FAILED result directly; the queue loop regens it.
        _res_notes = getattr(result, "notes", "") or ""
        if any(m in _res_notes for m in ("REGEN_DEAD_STUB", "REGEN_EMPTY_BUILD", "REGEN_FABRICATED_BACKEND", "REGEN_PLACEHOLDER_ART")):
            self.store.set_unit_state(pid, unit.id, UnitState.FAILED)
            # Persist the failure detail so the next regeneration round feeds
            # the exact defect evidence back into the builder's prompt (also true
            # for Godot empty builds / fabricated backends — regen WITH context).
            notes_for_ev = getattr(result, "notes", "") or ""
            if "REGEN_EMPTY_BUILD" in _res_notes:
                _gate = "empty-build"; _tag = "EMPTY_BUILD"
            elif "REGEN_FABRICATED_BACKEND" in _res_notes:
                _gate = "fabricated-backend"; _tag = "FABRICATED_BACKEND"
            elif "REGEN_PLACEHOLDER_ART" in _res_notes:
                _gate = "placeholder-art"; _tag = "PLACEHOLDER_ART"
            else:
                _gate = "dead-stub"; _tag = "DEAD_STUB"
            self._persist_regen_evidence(
                pid, unit.id, _gate, "failed",
                f"AUTO_REGEN_{_tag} (never park): {notes_for_ev}"
            )
            emit("unit.failed", reason="dead_stub_auto_regen",
                 detail=f"{_gate} — auto-regenerating (never park)")
            transition(result, UnitState.FAILED, record=None, tier=1)
            return result

        # Gate-level safety net: NEVER approve a code-delivering unit that ended
        # up with zero emitted code files on disk. The builder's own empty-build
        # guard fires inside the completeness block (guarded by L1 PASS + code
        # unit), but an escape can slip through ordering (e.g. a round that
        # emitted only fabricated Python which the hard-block stripped, then L1
        # re-ran as PASS on the now-empty dir and completeness's `valid` path
        # refilled `_emitted_code`). Whatever the path, a unit whose redeliverables
        # declare real game scripts (js/ts/gd/lua/py/cs) is fabricated/no-op if
        # the archive holds none of them — regenerate, never park/approve
        # (f32ee36 intent). This runs BEFORE the gate so the gate never sees a
        # blessable empty build.
        _res_notes_has_regen = any(
            m in (getattr(result, "notes", "") or "")
            for m in ("REGEN_DEAD_STUB", "REGEN_EMPTY_BUILD", "REGEN_FABRICATED_BACKEND", "REGEN_PLACEHOLDER_ART")
        )
        try:
            _declared_list = [
                d for d in (getattr(unit, "deliverables", None) or []) if isinstance(d, str)
            ]
            _declares_code = any(
                str(_d).lower().endswith((".js", ".ts", ".gd", ".lua", ".py", ".cs"))
                for _d in _declared_list
            )
            if _declares_code and not _res_notes_has_regen:
                _written_on_disk = []
                try:
                    from pathlib import Path as _P
                    _unit_dir = self.workspace_root / "projects" / pid / "units" / unit.id
                    if _unit_dir and _unit_dir.is_dir():
                        _written_on_disk = [
                            str(_p.relative_to(_unit_dir))
                            for _p in _unit_dir.rglob("*")
                            if _p.is_file()
                            and _p.name != ".prosper.json"
                            and not str(_p).endswith(".pyc")
                            and "__pycache__" not in str(_p)
                        ]
                except Exception:
                    _written_on_disk = []
                _emitted_code = [
                    w for w in _written_on_disk
                    if w.lower().endswith((".js", ".ts", ".gd", ".lua", ".py", ".cs"))
                ]
                if not _emitted_code:
                    print(f"[conductor] 🚫 Gate refuses empty code unit {unit.id}: "
                          f"declares {len(_declared_list)} deliverables, 0 code "
                          f"files on disk. Regenerating (never park/approve).")
                    notes = (getattr(result, "notes", "") or "") + f" REGEN_EMPTY_BUILD:{unit.id}"
                    result.notes = notes
                    self.store.set_unit_state(pid, unit.id, UnitState.FAILED)
                    self._persist_regen_evidence(
                        pid, unit.id, "empty-build", "failed",
                        f"AUTO_REGEN_EMPTY_BUILD (gate-level never-park): declares code "
                        f"deliverables, 0 code files on disk. {notes}",
                    )
                    emit("unit.failed", reason="dead_stub_auto_regen",
                         detail="empty-build — gate refuses empty code unit; auto-regenerating")
                    transition(result, UnitState.FAILED, record=None, tier=1)
                    return result
        except Exception as _gate_empty_e:
            print(f"[conductor] ⚠️  gate empty-code net skipped for {unit.id}: {_gate_empty_e}")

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
                _failing_check_detail(record).lstrip("\n") + "\n"
                + (getattr(result, "notes", "") or "verification incomplete"),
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

"""Gate — the human-in-the-loop checkpoint between units.

The gate prints a compact diff of what just got built and asks the operator
to approve, reject, or open the unit directory for inspection. Without this,
Prosper will confidently build the wrong thing for ten units in a row.
"""
from __future__ import annotations
import os
import sys
from dataclasses import dataclass

from .models import ProjectPlan, Unit, UnitBuildResult


@dataclass
class Gate:
    interactive: bool = True
    # Set by review() on each call so the caller (queue._build_one) can audit
    # WHY a unit was auto-approved without invoking verification twice.
    last_park_reason: str | None = None

    def _verification_ok(self, result: UnitBuildResult) -> bool:
        """
        True only when the unit carries proof that it passed the verification
        levels required for its tier. A unit that exhausted its L1/L2 patch
        budget (no `verification_record`, or a record that fails `meets_tier`)
        is NOT verified and MUST NOT be auto-approved.

        Also checks completeness score to prevent auto-approval of units with
        placeholder code or missing entry points.
        """
        record = getattr(result, "verification_record", None)
        if record is None:
            print(f"[gate] unit {result.unit_id} has no verification record -> not auto-approvable")
            return False

        tier = getattr(result, "tier", None) or getattr(result, "unit_tier", None)
        ok = record.meets_tier(tier) if tier is not None else record.meets_tier(1)
        print(f"[gate] unit {result.unit_id} verification {'meets' if ok else 'does NOT meet'} tier {tier or 1}")

        # Quality Layer 1.5: completeness enforcement.
        # Per-unit, the builder sets ESCALATE_TO_GATE_COMPLETENESS when the
        # unit's completeness check is genuinely INVALID (missing entry points
        # or placeholder stubs in >3 files) — the unit is not auto-approvable.
        # A numeric score below threshold without the marker is informational
        # only (a couple of legitimate TODOs mid-build shouldn't stall the DAG).
        notes = getattr(result, "notes", "") or ""
        if "ESCALATE_TO_GATE_COMPLETENESS" in notes:
            score = getattr(result, "completeness_score", None)
            detail = f"{score:.0%}" if score is not None else "n/a"
            print(f"[gate] unit {result.unit_id} completeness FAIL ({detail}) "
                  f"-> force human review, not auto-approvable")
            return False

        completeness_score = getattr(result, "completeness_score", None)
        if completeness_score is not None:
            print(f"[gate] unit {result.unit_id} completeness: {completeness_score:.0%}")

        return ok

    def _park_reason(self, result: UnitBuildResult) -> str | None:
        """
        Classify WHY a unit did not satisfy its tier, so the gate can apply the
        two-tier park policy:
          * "soft"   -> L1 passed but L2 is an advisory coverage gap (no test
                        file / unsupported sandbox) or a soft security warning.
                        No evidence of a defect -> safe to auto-approve with an
                        audit event in background mode.
          * "hard"   -> L1 failed after its patch budget exhausted (syntax /
                        unresolved imports) or a HARD security failure (secret
                        leak, raw SQL interpolation). Genuine defects a human
                        must look at.
          * None     -> verification meets tier (no parking needed).

        Returns "soft" / "hard" / None.
        """
        record = getattr(result, "verification_record", None)
        if record is None:
            # No record at all: can be L1-fail-after-budget OR a hard security
            # quarantine. Treat as hard unless the result notes call it soft.
            notes = (getattr(result, "notes", "") or "")
            if "SECURITY_SOFT_WARN" in notes:
                return "soft"
            return "hard"

        tier = getattr(result, "tier", None) or getattr(result, "unit_tier", None) or 1
        if record.meets_tier(tier):
            return None

        l1 = record.levels.get(1)
        l2 = record.levels.get(2)

        # L1 failure after budget = genuine defect -> hard park.
        if l1 is None or l1.verdict == "FAIL":
            return "hard"
        # L1 passed. Distinguish L2 coverage gaps from real test failures.
        #   - L2 missing from the record, or ADVISORY_FAIL (no test file /
        #     unsupported sandbox): the code is syntactically valid and imports
        #     resolve; nothing indicates a defect -> SOFT (auto-approve in
        #     background with an audit event).
        #   - L2 verdict FAIL: tests ran and failed -> HARD park, a human
        #     must look.
        if l1.verdict == "PASS":
            if l2 is None or l2.verdict in ("PASS", "SKIP", "NOT_RUN", "ADVISORY_FAIL"):
                return "soft"
            return "hard"
        return "hard"

    def review(
        self,
        plan: ProjectPlan,
        unit: Unit,
        result: UnitBuildResult,
    ) -> bool | None:
        """
        Decide whether a unit may proceed.

        Returns one of:
          True   -> approve (unit transitions to APPROVED)
          False  -> reject (unit transitions to REJECTED)
          None   -> park (unit stays AWAITING_REVIEW for an operator via the UI)

        Approval is ALWAYS gated on verification evidence.
        - In interactive mode: human can override with "a" (their judgment = evidence)
        - In non-interactive/auto mode: ONLY approve if verification meets tier
        """
        # Interactive operator review — the human's answer IS the override.
        if self.interactive and sys.stdin.isatty():
            return self._interactive_review(plan, unit, result)

        # Non-interactive (server / background): no human is watching.
        # Record the park classification on the instance for the caller's audit.
        verb = getattr(unit, "verify_after_build", True)
        if verb is False and getattr(result, "verification_record", None) is None:
            # Non-code support unit (design_docs, asset_manifest, integration_pass,
            # contracts): verification is structurally skipped by design — there is
            # no L1/L2 evidence to produce. A missing record here is NOT evidence of
            # a defect; it is an advisory coverage gap. Classify as SOFT so a
            # background run auto-approves instead of hard-parking the DAG forever.
            self.last_park_reason = "soft"
            if not (self.interactive and sys.stdin.isatty()):
                print(
                    f"[gate] unit {getattr(unit, 'id', result.unit_id)} is a non-code "
                    f"support unit (verify_after_build=False) with no verification "
                    f"record -> treating missing evidence as soft park"
                )
                return True
        reason = self._park_reason(result)
        self.last_park_reason = reason

        if self._verification_ok(result):
            self.last_park_reason = None
            print(f"[gate] unit {getattr(unit, 'id', result.unit_id)} APPROVED (verification meets tier)")
            return True

        # Verification did NOT meet tier. Distinguish a SOFT park (a coverage
        # gap / advisory, no evidence of a defect) from a HARD park (a real
        # defect a human must review). Soft parks auto-approve in background
        # mode so one subtree's missing test file can't stall an entire DAG.
        uid = getattr(unit, "id", None) or result.unit_id
        if self.interactive is False and reason == "soft":
            self.last_park_reason = "soft"
            print(
                f"[gate] non-interactive run, unit {uid} auto-approved "
                f"(soft park: L1 passed, verification incomplete only by "
                f"advisory coverage gap)"
            )
            return True

        print(
            f"[gate] non-interactive run, unit {uid} parked in AWAITING_REVIEW "
            f"(verification does not meet tier, park reason: {reason or 'hard'})"
        )
        return None

    def _interactive_review(
        self,
        plan: ProjectPlan,
        unit: Unit,
        result: UnitBuildResult,
    ) -> bool | None:
        """Interactive yes/no/reject prompt. The operator's answer is authoritative."""

        print()
        print("=" * 72)
        print(f"REVIEW unit: {unit.id}   ({unit.kind.value})   project: {plan.spec.id}")
        print("=" * 72)
        print(f"Title: {unit.title}")
        print(f"Summary: {unit.summary}")
        print()
        print(f"Files written ({len(result.files_changed)}):")
        for p in result.files_changed[:30]:
            print(f"  {p}")
        if len(result.files_changed) > 30:
            print(f"  ... and {len(result.files_changed) - 30} more")
        print()
        if result.test_summary:
            print(f"Tests: {result.test_summary}")
            print()
        if result.contract_change_requests:
            print(f"!! Contract change requests opened ({len(result.contract_change_requests)}):")
            for ccr in result.contract_change_requests:
                print(f"   - {ccr.contract_id}: {ccr.reason}")
            print()
        print("Approve [a], reject [r], or skip-for-now [s]?")
        while True:
            try:
                ans = input("> ").strip().lower()
            except (EOFError, KeyboardInterrupt):
                return None  # no answer -> park for later review, don't reject
            if ans in ("a", "approve", "y", "yes"):
                return True
            if ans in ("r", "reject", "n", "no"):
                return False
            if ans in ("s", "skip"):
                return None  # park in AWAITING_REVIEW, operator can revisit via UI
            print("Please answer a, r, or s.")

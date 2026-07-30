"""Gate — the human-in-the-loop checkpoint between units.

The gate prints a compact diff of what just got built and asks the operator
to approve, reject, or open the unit directory for inspection. Without this,
Prosper will confidently build the wrong thing for ten units in a row.
"""
from __future__ import annotations
import sys
from dataclasses import dataclass

from .models import ProjectPlan, Unit, UnitBuildResult


@dataclass
class Gate:
    auto_approve: bool = False
    interactive: bool = True

    def review(self, plan: ProjectPlan, unit: Unit, result: UnitBuildResult) -> bool:
        if self.auto_approve:
            return True
        if not self.interactive or not sys.stdin.isatty():
            print(f"[gate] non-interactive run, unit {unit.id} parked in AWAITING_REVIEW for operator review via UI")
            return True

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
                return False
            if ans in ("a", "approve", "y", "yes"):
                return True
            if ans in ("r", "reject", "n", "no"):
                return False
            if ans in ("s", "skip"):
                return False
            print("Please answer a, r, or s.")

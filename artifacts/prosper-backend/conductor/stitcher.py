"""Stitcher — handles ContractChangeRequests so contract drift never happens silently.

When a unit asks to change a contract it consumes:
  1. Operator approves the new body (or rejects).
  2. Registry gets a new contract version.
  3. Every downstream unit that consumed the old version is marked
     pending-rebuild so the queue picks them up again.

Without this loop, "split big project into small units" produces a pile of
units that each compile in isolation and break together. With it, contract
changes propagate explicitly.
"""
from __future__ import annotations
import sys
from dataclasses import dataclass

from .models import Contract, ContractKind, ProjectPlan, UnitState
from .registry import ContractRegistry
from .state import Store


@dataclass
class Stitcher:
    plan: ProjectPlan
    store: Store
    registry: ContractRegistry
    interactive: bool = True

    def process_open(self) -> int:
        opened = self.store.open_change_requests(self.plan.spec.id)
        if not opened:
            return 0

        by_id = {u.id: u for u in self.plan.units}
        resolved = 0

        for ccr_id, ccr in opened:
            print(f"\n--- Contract change request #{ccr_id} ---")
            print(f"Requested by: {ccr.requested_by}")
            print(f"Contract:     {ccr.contract_id}")
            print(f"Reason:       {ccr.reason}")
            print(f"Proposed body (first 800 chars):")
            print(ccr.proposed_body[:800])

            # In interactive mode, prompt. In non-interactive (API), don't auto-approve CCRs.
            if self.interactive and sys.stdin.isatty():
                approve = self._prompt()
            else:
                print("Non-interactive mode: CCR parked for manual review via UI")
                approve = False
            if not approve:
                print("Skipped — request stays open.")
                continue

            owner_unit = next(
                (u for u in self.plan.units if ccr.contract_id in u.contracts_out),
                None,
            )
            kind = self._guess_kind(ccr.proposed_body)
            owner_id = owner_unit.id if owner_unit else ccr.requested_by
            new_version = self.registry.latest_version(ccr.contract_id) + 1
            self.registry.write(Contract(
                id=ccr.contract_id, kind=kind, owner_unit=owner_id,
                version=new_version, body=ccr.proposed_body,
            ))
            print(f"Wrote {ccr.contract_id} v{new_version}")

            for u in self.plan.units:
                if ccr.contract_id in u.contracts_in and u.id != ccr.requested_by:
                    cur = self.store.get_unit_state(self.plan.spec.id, u.id)
                    if cur in (UnitState.APPROVED, UnitState.AWAITING_REVIEW, UnitState.REJECTED):
                        self.store.set_unit_state(self.plan.spec.id, u.id, UnitState.PENDING)
                        print(f"  marked downstream unit {u.id} for rebuild")

            self.store.resolve_change_request(ccr_id)
            resolved += 1

            if owner_unit and owner_unit.id != ccr.requested_by:
                cur = self.store.get_unit_state(self.plan.spec.id, owner_unit.id)
                if cur == UnitState.APPROVED:
                    self.store.set_unit_state(self.plan.spec.id, owner_unit.id, UnitState.PENDING)
                    print(f"  marked owner unit {owner_unit.id} for rebuild (it owns this contract)")

            _ = by_id
        return resolved

    def _prompt(self) -> bool:
        if not sys.stdin.isatty():
            return False
        while True:
            ans = input("Apply this contract change? [y/N] ").strip().lower()
            if ans in ("y", "yes"):
                return True
            if ans in ("", "n", "no"):
                return False

    @staticmethod
    def _guess_kind(body: str) -> ContractKind:
        b = body.lstrip()
        if b.startswith("openapi:") or "openapi:" in b[:200]:
            return ContractKind.OPENAPI
        if b.startswith("{") or b.startswith("["):
            return ContractKind.JSONSCHEMA
        if b.upper().startswith(("CREATE TABLE", "ALTER TABLE", "DROP TABLE")) or "CREATE TABLE" in b[:200].upper():
            return ContractKind.SQL
        return ContractKind.TYPES

"""
State Machine — CC0-V2 Guard-Enforced Transitions
==================================================
The ONLY sanctioned way to change unit.state. Direct assignment is
forbidden everywhere else in the codebase — enforced by CC0-V2's grep audit.
"""
from __future__ import annotations

from conductor.models import UnitState
from conductor.verification_record import VerificationRecord


ALLOWED = {
    (UnitState.PENDING, UnitState.READY),
    (UnitState.READY, UnitState.BUILDING),
    (UnitState.BUILDING, UnitState.AWAITING_REVIEW),
    (UnitState.AWAITING_REVIEW, UnitState.APPROVED),
    (UnitState.AWAITING_REVIEW, UnitState.REJECTED),
    (UnitState.AWAITING_REVIEW, UnitState.READY),   # replay a parked unit
    (UnitState.REJECTED, UnitState.READY),      # replay
    (UnitState.BLOCKED, UnitState.READY),
    (UnitState.BUILDING, UnitState.FAILED),
    # BUG-019: transient provider failures retry — a FAILED unit may return
    # to PENDING for a fresh build attempt instead of permanently halting.
    (UnitState.FAILED, UnitState.PENDING),
}

# Same-state transitions are always safe no-ops (idempotent), so that cached /
# legacy records and parallel failures that re-assert the current state cannot
# crash the state machine with ValueError.
IDEMPOTENT = {UnitState.FAILED, UnitState.APPROVED, UnitState.REJECTED,
              UnitState.AWAITING_REVIEW, UnitState.BUILDING, UnitState.READY}


def transition(
    unit,
    to_state: UnitState,
    record: VerificationRecord | None = None,
    tier: int | None = None,
    human_override: bool = False,
) -> None:
    """
    The ONLY sanctioned way to change unit.state. Direct assignment is
    forbidden everywhere else in the codebase — enforced by CC0-V2's grep audit.

    Accepts either a `Unit` (has `.id`) or a `UnitBuildResult`
    (has `.unit_id`) — helper `_unit_ref()` resolves the id either way.
    """
    uid = getattr(unit, "id", None) or getattr(unit, "unit_id", None)
    from_state = unit.state
    if from_state == to_state and from_state in IDEMPOTENT:
        # Idempotent same-state: no-op (optionally refresh the record).
        if record is not None:
            unit.verification_record = record
        return
    if (from_state, to_state) not in ALLOWED:
        raise ValueError(f"Illegal transition {from_state} -> {to_state} for unit {uid}")

    if to_state == UnitState.APPROVED and not human_override:
        if record is None:
            raise ValueError(f"Cannot APPROVE unit {uid} without a VerificationRecord")
        if tier is not None and not record.meets_tier(tier):
            raise ValueError(
                f"Unit {uid} does not meet required verification levels for tier {tier}"
            )

        # L3 verification is required for tier 2+ multi-service games
        if tier is not None and tier >= 2:
            # Check if L3 result exists and passed
            l3_result = record.levels.get(3)
            if l3_result is None or l3_result.verdict != "PASS":
                raise ValueError(
                    f"Unit {uid} tier {tier} requires passing L3 verification for APPROVED"
                )

    unit.state = to_state
    unit.verification_record = record
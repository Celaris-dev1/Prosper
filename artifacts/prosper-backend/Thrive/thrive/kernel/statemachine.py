"""Strict goal state machine (assessment 2.2).

created → planning → policy_check → awaiting_approval → executing →
verifying → planning | completed | paused | failed | escalated | cancelled

Every transition is validated, journaled to the trace and audit log.
"""
from __future__ import annotations

from ..ids import iso

CREATED = "created"
PLANNING = "planning"
POLICY_CHECK = "policy_check"
AWAITING_APPROVAL = "awaiting_approval"
EXECUTING = "executing"
VERIFYING = "verifying"
COMPLETED = "completed"
PAUSED = "paused"
FAILED = "failed"
ESCALATED = "escalated"
CANCELLED = "cancelled"

TERMINAL = {COMPLETED, FAILED, CANCELLED}

ALLOWED: dict[str, set[str]] = {
    CREATED: {PLANNING, PAUSED, FAILED, CANCELLED},
    PLANNING: {POLICY_CHECK, VERIFYING, COMPLETED, ESCALATED, PAUSED,
               FAILED, CANCELLED},
    # planning→VERIFYING: planner proposed done; verifier still decides.
    # planning→COMPLETED: deterministic criteria already verified true.
    POLICY_CHECK: {EXECUTING, AWAITING_APPROVAL, PLANNING, PAUSED, FAILED,
                   CANCELLED},
    # policy_check→PLANNING: action denied by policy (e.g. unknown tool).
    AWAITING_APPROVAL: {EXECUTING, POLICY_CHECK, PLANNING, VERIFYING,
                        PAUSED, FAILED, CANCELLED},
    # denied/expired approval returns the loop to planning via POLICY_CHECK.
    # awaiting_approval→VERIFYING: a resolved human-confirm checkpoint
    # re-enters verification directly (no action to execute).
    EXECUTING: {VERIFYING, PLANNING, FAILED, PAUSED, CANCELLED},
    VERIFYING: {PLANNING, COMPLETED, AWAITING_APPROVAL, ESCALATED, PAUSED,
                FAILED, CANCELLED},
    # verifying→AWAITING_APPROVAL: a human_confirm criterion parks the
    # goal until the operator answers — waiting is not failing.
    PAUSED: {PLANNING, EXECUTING, FAILED, CANCELLED},
    ESCALATED: {PLANNING, FAILED, CANCELLED},
    # terminal states accept nothing — journaled history only
    COMPLETED: set(),
    FAILED: set(),
    CANCELLED: set(),
}


class IllegalTransition(Exception):
    def __init__(self, current: str, target: str):
        super().__init__(
            f"illegal state transition {current!r} -> {target!r}")
        self.current = current
        self.target = target


class StateMachine:
    def __init__(self, store):
        self.store = store

    def transition(self, goal: dict, target: str, reason: str = "",
                   actor: str = "loop") -> str:
        # always validate against the STORED status, never a stale
        # snapshot — cancel/complete from another task must win instantly
        fresh = self.store.get_goal(goal["id"])
        current = fresh["status"] if fresh else goal["status"]
        goal["status"] = current
        if current == target:
            return current
        if target not in ALLOWED.get(current, set()):
            raise IllegalTransition(current, target)
        now = iso()
        fields: dict = {"status": target}
        if target in TERMINAL or target == ESCALATED:
            fields["finished_at"] = now
        if target == PLANNING and current == PAUSED:
            fields["pause_reason"] = None
        self.store.set_goal_fields(goal["id"], **fields)
        self.store.add_step(
            goal["id"], "state_transition",
            summary=f"{current} -> {target}" + (f" ({reason})" if reason else ""),
            payload={"from": current, "to": target, "reason": reason})
        self.store.audit(actor, "goal", "state_transition",
                         "goal", goal["id"],
                         {"from": current, "to": target, "reason": reason})
        goal["status"] = target
        return target

"""Approval / checkpoint service (design section 11, assessment 2.5).

- Approvals authorize the immutable action (exact tool/version + canonical
  args hash), never natural-language intent. Any arg change invalidates.
- Deny-on-timeout ALWAYS — silence is never consent, no exception for
  act_physical.
- Snooze pauses the wait and resets the timeout exactly once.
- Per-goal serialization; cross-goal parallelism preserved.
- Push notifications are alerts only; act_physical additionally requires a
  confirm-your-confirm step backed by a fresh-assurance session.
"""
from __future__ import annotations

import json

from .ids import args_hash, iso, new_id, utcnow
from .kernel.policy import ACT_PHYSICAL, TIER_ORDER


class ApprovalDenied(Exception):
    pass


class NotEligible(Exception):
    pass


def risk_summary(tool_name: str, args: dict, tier: str) -> str:
    """Deterministic human-readable summary — not raw args."""
    if tier == ACT_PHYSICAL:
        return ("PHYSICAL world action with no undo. Requires you "
                "physically watching and a hardware e-stop armed.")
    key_args = {k: v for k, v in list(args.items())[:3]}
    return (f"'{tool_name}' would run at tier '{tier}' with "
            f"{json.dumps(key_args)[:200]}. This cannot be undone "
            f"automatically." if tier == "act_irreversible" else
            f"'{tool_name}' at tier '{tier}'.")


class ApprovalService:
    def __init__(self, store, settings):
        self.store = store
        self.settings = settings

    # -- creation ---------------------------------------------------------

    def request(self, goal_id: str, action_id: str, tool_name: str,
                tool_args: dict, permission_tier: str,
                decision_summary: str,
                operator_fresh_ok: bool = False) -> dict:
        ahash = args_hash(tool_name, tool_args)
        # Invariant: every approval must have a backing action_attempts
        # row (assessment 2.5: approvals authorize the exact action).
        # The loop writes the row before request() — but callers that
        # use approvals.request() directly (tests, future surfaces)
        # must not be able to skip that step. Create the row here if
        # it doesn't already exist; the synthetic _verify_confirm
        # checkpoint has no action, so the exception is documented.
        if tool_name != "_verify_confirm":
            existing = self.store.one(
                "SELECT id FROM action_attempts WHERE id=?",
                (action_id,))
            if existing is None:
                from .ids import canonical_json as _cj
                self.store.insert("action_attempts", {
                    "id": action_id, "goal_id": goal_id,
                    "idempotency_key": f"{goal_id}:{ahash}",
                    "tool_name": tool_name, "tool_version": "1",
                    "args_canonical_json": _cj(tool_args),
                    "args_hash": ahash,
                    "effective_tier": permission_tier,
                    "policy_reasons_json": _cj(
                        ["created-by-approval-request"]),
                    "status": "pending", "created_at": iso(),
                })
        redacted = self._redact(tool_args)
        timeout = (self.settings.physical_approval_timeout_minutes
                   if permission_tier == ACT_PHYSICAL else
                   self.settings.approval_default_timeout_minutes)
        row = self.store.insert("approval_requests", {
            "id": new_id("apr"), "goal_id": goal_id,
            "action_id": action_id, "action_hash": ahash,
            "tool_name": tool_name,
            "args_redacted_json": json.dumps(redacted),
            "permission_tier": permission_tier,
            "decision_summary": decision_summary[:1000],
            "risk_summary": risk_summary(tool_name, redacted,
                                         permission_tier),
            "expires_policy": "deny_on_timeout",
            "timeout_minutes": timeout,
            "created_at": iso(),
        })
        return self.get(row["id"])

    @staticmethod
    def _redact(args: dict) -> dict:
        """Secret-shaped values never appear in approval payloads/logs."""
        out = {}
        for k, v in args.items():
            kl = k.lower()
            if any(s in kl for s in ("secret", "token", "password",
                                     "api_key")):
                out[k] = "***redacted***"
            elif isinstance(v, dict):
                out[k] = ApprovalService._redact(v)
            else:
                out[k] = v
        return out

    def get(self, approval_id: str) -> dict | None:
        r = self.store.one("SELECT * FROM approval_requests WHERE id=?",
                           (approval_id,))
        if r:
            r["args_redacted"] = json.loads(
                r.pop("args_redacted_json"))
        return r

    # -- expiry sweep ------------------------------------------------------

    @staticmethod
    def _deadline(r: dict):
        from .kernel.store import datetime_fromiso
        if r["snooze_extended_until"]:
            return datetime_fromiso(r["snooze_extended_until"])
        if r["timeout_minutes"]:
            from .kernel.store import datetime_fromiso
            created = datetime_fromiso(r["created_at"])
            from datetime import timedelta
            return created + timedelta(minutes=r["timeout_minutes"])
        return None

    def _is_expired(self, r: dict) -> bool:
        d = self._deadline(r)
        return d is not None and utcnow() >= d

    def sweep_expired(self) -> int:
        """Expired == denied (deny-on-timeout). Called by loop + API poll."""
        rows = self.store.query(
            "SELECT * FROM approval_requests WHERE status='pending'")
        n = 0
        for r in rows:
            if self._is_expired(r):
                self.store.update("approval_requests", r["id"], {
                    "status": "expired", "approver_id": "system",
                    "decided_at": iso()})
                self.store.audit("system", "approval", "expire",
                                 "approval", r["id"],
                                 {"goal": r["goal_id"]})
                n += 1
        return n

    # -- decisions ---------------------------------------------------------

    def eligible(self, operator: dict, tier: str) -> bool:
        role = operator["role"]
        if role == "admin":
            base = True
        elif role == "standard":
            base = TIER_ORDER.get(tier, 99) <= \
                TIER_ORDER["act_reversible"]
        else:
            base = False
        if tier == ACT_PHYSICAL:
            return bool(operator["can_approve_physical"]) and \
                role == "admin"
        return base

    def decide(self, approval_id: str, approver_id: str, decision: str,
               note: str = "") -> dict:
        cur = self.get(approval_id)
        if not cur:
            raise ApprovalDenied("unknown approval")
        if cur["status"] != "pending":
            raise ApprovalDenied(
                f"already resolved: {cur['status']}")
        # assessment 2.5: approvals authorize the exact action row.
        # If the action_attempts row was ever deleted, the approval
        # must NOT silently authorize a phantom action. The synthetic
        # _verify_confirm checkpoint created by the verifier has no
        # action_attempts row by design (verifier is the authority,
        # no real tool to execute) — guard only real tool approvals.
        if cur["tool_name"] != "_verify_confirm":
            action = self.store.one(
                "SELECT id, status FROM action_attempts WHERE id=?",
                (cur["action_id"],))
            if action is None:
                raise ApprovalDenied(
                    "orphaned approval: action row missing; refuse "
                    "rather than authorize a phantom")
        if self._is_expired(cur):
            # deny-on-timeout wins over a late decision
            self.store.update("approval_requests", approval_id, {
                "status": "expired", "approver_id": approver_id,
                "decided_at": iso()})
            raise ApprovalDenied("expired: deny-on-timeout")

        if decision not in ("approve", "deny"):
            raise ValueError(decision)

        updates = {"status":
                   "approved" if decision == "approve" else "denied",
                   "approver_id": approver_id, "decided_at": iso()}
        self.store.update("approval_requests", approval_id, updates)
        self.store.audit(approver_id, "approval", decision, "approval",
                         approval_id,
                         {"goal": cur["goal_id"],
                          "action_hash": cur["action_hash"][:16],
                          "tier": cur["permission_tier"], "note": note})
        return self.get(approval_id)

    def snooze(self, approval_id: str, minutes: int | None = None) -> dict:
        cur = self.get(approval_id)
        if not cur or cur["status"] != "pending":
            raise ApprovalDenied("not pending")
        if cur["snooze_used"]:
            raise ApprovalDenied("snooze already used once")
        mins = minutes or cur["timeout_minutes"] or 30
        from datetime import timedelta
        until = utcnow() + timedelta(minutes=mins)
        self.store.update("approval_requests", approval_id, {
            "snooze_used": 1,
            "snooze_extended_until": iso(until),
        })
        return self.get(approval_id)

    def confirm_physical(self, approval_id: str, session_token: str,
                         sessions_svc) -> dict:
        """Confirm-your-confirm: second explicit step for act_physical,
        requiring a fresh high-assurance session."""
        cur = self.get(approval_id)
        if not cur or cur["status"] != "approved" or \
                cur["permission_tier"] != ACT_PHYSICAL:
            raise ApprovalDenied("physical confirm needs an approved "
                                 "physical action")
        sess = sessions_svc.resolve_session(session_token)
        if not sess or not sessions_svc.fresh_assurance(sess):
            raise NotEligible(
                "fresh high-assurance session required for physical "
                "confirm")
        self.store.update("approval_requests", approval_id,
                          {"physical_confirmed": 1})
        return self.get(approval_id)

    # -- queries -----------------------------------------------------------

    def queue(self) -> list[dict]:
        self.sweep_expired()
        rows = self.store.query(
            "SELECT * FROM approval_requests WHERE status='pending'")
        rows.sort(key=lambda r: (-TIER_ORDER.get(r["permission_tier"], 0),
                                 r["created_at"]))
        return [self.get(r["id"]) for r in rows]

    def history(self, goal_id: str | None = None) -> list[dict]:
        if goal_id:
            rows = self.store.query(
                "SELECT * FROM approval_requests WHERE goal_id=? "
                "ORDER BY created_at DESC", (goal_id,))
        else:
            rows = self.store.query(
                "SELECT * FROM approval_requests ORDER BY created_at "
                "DESC LIMIT 500")
        out = []
        for r in rows:
            r["args_redacted"] = json.loads(
                r.pop("args_redacted_json"))
            out.append(r)
        return out

    async def wait_for(self, approval_id: str,
                       poll_s: float = 0.2) -> dict:
        """Per-goal serialization point: the goal's own loop blocks here;
        other goals' loops are separate tasks and unaffected."""
        import asyncio
        while True:
            cur = self.get(approval_id)
            assert cur is not None
            if cur["status"] != "pending":
                return cur
            self.sweep_expired()
            cur = self.get(approval_id)
            if cur["status"] != "pending":
                return cur
            await asyncio.sleep(poll_s)

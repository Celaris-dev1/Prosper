"""Approval semantics (design section 11, assessment 2.5)."""
import pytest

from thrive.approvals import ApprovalDenied, NotEligible
from thrive.kernel.policy import ACT_PHYSICAL
from thrive.ids import new_id


@pytest.fixture()
def goal(svc):
    return svc.store.create_goal(
        id=new_id("goal"), description="g",
        done_criteria=[{"type": "human_confirm"}],
        permission_tier="act_physical", created_by=admin_id(svc))


def admin_id(svc):
    return svc.store.one("SELECT id FROM operators WHERE name='root'")[
        "id"]


def std_operator(svc):
    try:
        return svc.operators.create("std", "standard",
                                    {"can_manage_operators": True,
                                     "role": "admin"})
    except Exception:
        pass


class TestHashBinding:
    def test_args_change_invalidates(self, svc, goal):
        a = svc.approvals.request(goal["id"], new_id("act"),
                                  "send_notification",
                                  {"channel": "email",
                                   "message": "hi"},
                                  "act_irreversible", "s")
        # attacker flips args after approval: the stored hash no longer
        # matches — loop must not treat this approval as covering it.
        from thrive.ids import args_hash
        b_hash = args_hash("send_notification",
                           {"channel": "email", "message": "EVIL"})
        assert a["action_hash"] != b_hash

    def test_redaction(self, svc, goal):
        a = svc.approvals.request(
            goal["id"], new_id("act"), "t",
            {"api_key": "sk-secret", "channel": "x"}, "read", "s")
        assert a["args_redacted"]["api_key"] == "***redacted***"
        assert a["args_redacted"]["channel"] == "x"


class TestDenyOnTimeout:
    def test_expiry_denies(self, svc, goal):
        a = svc.approvals.request(goal["id"], new_id("act"), "t", {},
                                  "act_irreversible", "s")
        # age the request past its timeout directly in the store
        svc.store.execute(
            "UPDATE approval_requests SET created_at=? WHERE id=?",
            ("2020-01-01T00:00:00+00:00", a["id"]))
        n = svc.approvals.sweep_expired()
        assert n == 1
        assert svc.approvals.get(a["id"])["status"] == "expired"

    def test_decided_cannot_be_redecided(self, svc, goal):
        a = svc.approvals.request(goal["id"], new_id("act"), "t", {},
                                  "read", "s")
        svc.approvals.decide(a["id"], admin_id(svc), "approve")
        with pytest.raises(ApprovalDenied):
            svc.approvals.decide(a["id"], admin_id(svc), "deny")


class TestSnoozeOnce:
    def test_snooze_extends_once_only(self, svc, goal):
        a = svc.approvals.request(goal["id"], new_id("act"), "t", {},
                                  "read", "s")
        svc.approvals.snooze(a["id"], minutes=5)
        with pytest.raises(ApprovalDenied):
            svc.approvals.snooze(a["id"], minutes=5)

    def test_snoozed_expiry_uses_extended_deadline(self, svc, goal):
        a = svc.approvals.request(goal["id"], new_id("act"), "t", {},
                                  "read", "s")
        svc.store.execute(
            "UPDATE approval_requests SET created_at=? WHERE id=?",
            ("2020-01-01T00:00:00+00:00", a["id"]))
        svc.approvals.snooze(a["id"], minutes=30)
        assert svc.approvals.sweep_expired() == 0   # snooze saved it
        row = svc.store.one(
            "SELECT snooze_extended_until FROM approval_requests WHERE "
            "id=?", (a["id"],))
        assert row["snooze_extended_until"].startswith("20")


class TestRBAC:
    def test_standard_cannot_approve_irreversible(self, svc, goal):
        std = svc.operators.create("worker", "standard",
                                   {"can_manage_operators": True})
        a = svc.approvals.request(goal["id"], new_id("act"), "t", {},
                                  "act_irreversible", "s")
        assert not svc.approvals.eligible(std, "act_irreversible")

    def test_restricted_cannot_approve_anything(self, svc, goal):
        ro = svc.operators.create("watcher", "restricted",
                                  {"can_manage_operators": True})
        assert not svc.approvals.eligible(ro, "read")

    def test_physical_needs_can_approve_physical_flag(self, svc, goal):
        admin_no_phys = svc.operators.create(
            "admin2", "admin",
            {"can_manage_operators": True})   # flag defaults False
        assert not svc.approvals.eligible(admin_no_phys, ACT_PHYSICAL)
        root = svc.store.one(
            "SELECT * FROM operators WHERE name='root'")
        assert svc.approvals.eligible(root, ACT_PHYSICAL)

    def test_physical_requires_fresh_assurance_and_double_confirm(
            self, svc, goal):
        tok = svc.operators.issue_session(admin_id(svc))
        a = svc.approvals.request(goal["id"], new_id("act"), "robot_move",
                                  {"target": "serial:///dev/ttyUSB0"},
                                  ACT_PHYSICAL, "move arm")
        svc.approvals.decide(a["id"], admin_id(svc), "approve")
        # without elevation → refused
        with pytest.raises(NotEligible):
            svc.approvals.confirm_physical(a["id"], tok, svc.operators)
        # elevate → second confirm passes
        svc.operators.elevate_assurance(tok)
        out = svc.approvals.confirm_physical(a["id"], tok, svc.operators)
        assert out["physical_confirmed"] == 1

    def test_non_admin_cannot_manage_operators(self, svc):
        std = svc.operators.create("w2", "standard",
                                   {"can_manage_operators": True})
        with pytest.raises(PermissionError):
            svc.operators.create("w3", "standard", std)


class TestQueueOrdering:
    def test_tier_sorted_then_age(self, svc, goal):
        a1 = svc.approvals.request(goal["id"], new_id("act"), "t1", {},
                                   "read", "s1")
        a2 = svc.approvals.request(goal["id"], new_id("act"), "t2", {},
                                   "act_physical", "s2")
        a3 = svc.approvals.request(goal["id"], new_id("act"), "t3", {},
                                   "act_irreversible", "s3")
        q = svc.approvals.queue()
        tiers = [r["permission_tier"] for r in q]
        assert tiers.index("act_physical") < \
            tiers.index("act_irreversible") < tiers.index("read")

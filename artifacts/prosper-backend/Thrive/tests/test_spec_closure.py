"""Spec-closure tests for the items added in the latest pass:

- approval.request() enforces the action_attempts row invariant
  (assessment 2.5 closure)
- approval.decide() refuses orphaned approvals (assessment 2.5)
- /proactivity/triggers/{name}/revise endpoint exists and bumps version
  back to dry_run (assessment 2.12)
- /memory/{item_id} DELETE requires clearance >= the item's access_label
  (assessment 2.10)
- registry.register_mcp_server typo fix: "requarantined" key
- Telegram bridge and voice skeleton import without side effects
"""
import uuid

import pytest


def _gid():
    return f"goal_{uuid.uuid4().hex[:10]}"


def _admin(svc):
    return svc.store.one(
        "SELECT * FROM operators WHERE role='admin' AND name='root'")


@pytest.fixture()
def goal(svc):
    return svc.store.create_goal(
        id=_gid(), description="g", done_criteria=[
            {"type": "human_confirm"}],
        permission_tier="act_reversible", created_by="x")


class TestApprovalActionRowInvariant:
    def test_request_creates_action_row_if_missing(self, svc, goal):
        """Direct callers (tests, future surfaces) must not be able to
        create an approval without a backing action_attempts row."""
        from thrive.ids import new_id
        aid = new_id("act")
        apr = svc.approvals.request(goal["id"], aid, "robot_move",
                                    {"target": "serial:///dev/ttyUSB0"},
                                    "act_physical", "test")
        row = svc.store.one(
            "SELECT id, effective_tier FROM action_attempts WHERE id=?",
            (aid,))
        assert row is not None
        assert row["effective_tier"] == "act_physical"
        assert apr["action_id"] == aid

    def test_request_does_not_duplicate_existing_action_row(
            self, svc, goal):
        """If the caller already wrote the row (the loop path), request
        must not insert a second one — same idempotency key would fail."""
        from thrive.ids import args_hash, canonical_json, new_id
        aid = new_id("act")
        args = {"x": 1}
        ah = args_hash("some_tool", args)
        # simulate the loop having written the row first
        svc.store.insert("action_attempts", {
            "id": aid, "goal_id": goal["id"],
            "idempotency_key": f"{goal['id']}:{ah}",
            "tool_name": "some_tool", "tool_version": "1",
            "args_canonical_json": canonical_json(args), "args_hash": ah,
            "effective_tier": "act_irreversible",
            "policy_reasons_json": canonical_json(["loop"]),
            "status": "pending", "created_at": "2026-01-01T00:00:00+00:00",
        })
        apr = svc.approvals.request(goal["id"], aid, "some_tool", args,
                                    "act_irreversible", "t")
        assert apr["action_id"] == aid
        # still exactly one row
        n = svc.store.one(
            "SELECT COUNT(*) AS c FROM action_attempts WHERE id=?",
            (aid,))["c"]
        assert n == 1


class TestOrphanApprovalGuard:
    def test_decide_refuses_orphaned_approval(self, svc, goal):
        """If the action row is deleted between request and decide, the
        approval must not silently authorize a phantom action."""
        from thrive.ids import new_id
        aid = new_id("act")
        svc.approvals.request(goal["id"], aid, "some_tool", {"x": 1},
                              "act_irreversible", "t")
        # simulate row deletion (would only happen in a corrupt DB
        # state, but the guard must still fire)
        svc.store.execute("DELETE FROM action_attempts WHERE id=?",
                          (aid,))
        aprs = svc.approvals.history(goal["id"])
        apr = next(a for a in aprs if a["action_id"] == aid)
        from thrive.approvals import ApprovalDenied
        with pytest.raises(ApprovalDenied, match="orphaned"):
            svc.approvals.decide(apr["id"], _admin(svc)["id"], "approve")

    def test_decide_still_allows_verify_confirm_without_action_row(
            self, svc, goal):
        """The synthetic _verify_confirm checkpoint has no real tool
        action; it must still be approvable."""
        from thrive.ids import new_id
        apr = svc.approvals.request(goal["id"], new_id("act"),
                                    "_verify_confirm", {"claim": "ok"},
                                    "read", "confirm")
        # the request path does not create a row for the synthetic
        assert svc.store.one(
            "SELECT id FROM action_attempts WHERE id=?",
            (apr["action_id"],)) is None
        # ...but decide still works
        out = svc.approvals.decide(apr["id"], _admin(svc)["id"], "approve")
        assert out["status"] == "approved"


class TestMemoryAccessLabelEnforcement:
    def test_restricted_cannot_forget_operator_labeled(self, client, svc):
        # admin stores an operator-labeled crystal
        rec = svc.memory.add("t", "body body body", topic="t",
                             access_label="operator")
        from tests.conftest import THRIEVE_ROOT  # noqa: F401
        # create a restricted operator
        op = svc.operators.create("restr", "restricted",
                                  {"can_manage_operators": True})
        from fastapi.testclient import TestClient
        c = TestClient(client.app)
        tok = svc.operators.issue_session(op["id"])
        c.headers["Authorization"] = "Bearer " + tok
        r = c.delete(f"/memory/{rec['id']}")
        assert r.status_code == 403
        # admin still can
        r2 = client.delete(f"/memory/{rec['id']}")
        assert r2.status_code == 200
        assert r2.json()["forgotten"] == rec["id"]


class TestTriggerReviseEndpoint:
    def test_revise_bumps_version_and_returns_to_dry_run(
            self, client, svc):
        # promote to live first
        trig = svc.triggers.get("calendar-conflict")
        # seed some events to satisfy the bar, then promote
        for _ in range(20):
            svc.store.insert("trigger_events", {
                "trigger_name": "calendar-conflict",
                "trigger_version": trig["version"],
                "fired_at": "2026-01-01T00:00:00+00:00",
                "payload_json": "{}", "proposed_action_json": "{}",
                "executed": 0, "verdict": "correct",
                "verdict_at": "2026-01-01T00:01:00+00:00",
                "verdict_by": _admin(svc)["id"], "latency_ms": 0})
        svc.triggers.promote("calendar-conflict", _admin(svc))
        live = svc.triggers.get("calendar-conflict")
        assert live["mode"] == "live"
        old_v = live["version"]
        # revise via API
        r = client.post(
            "/proactivity/triggers/calendar-conflict/revise",
            json={"cooldown_minutes": 999})
        assert r.status_code == 200
        out = r.json()
        assert out["mode"] == "dry_run"   # material change => dry_run
        assert out["version"] == old_v + 1
        assert out["cooldown_minutes"] == 999


class TestRegistryRequarantineKey:
    def test_requarantined_key_present(self, svc):
        # first registration: no prior schema, no requarantine
        s1 = svc.registry.register_mcp_server(
            "gh", [{"name": "list_prs", "baseline_tier": "read",
                    "read_only": True, "schema_version": "1"}], "pin1")
        assert "requarantined" in s1
        # schema bump on the same tool name
        s2 = svc.registry.register_mcp_server(
            "gh", [{"name": "list_prs", "baseline_tier": "read",
                    "read_only": True, "schema_version": "2"}], "pin2")
        assert "requarantined" in s2
        assert s2["requarantined"] == ["mcp.gh.list_prs"]


class TestSurfaceAndVoiceImports:
    def test_telegram_bridge_imports(self):
        from thrive.surfaces import telegram
        assert hasattr(telegram, "TelegramBridge")
        assert callable(telegram.main)

    def test_voice_skeleton_imports(self):
        from thrive.voice import (ElevenLabsTTS, GroqSTT, STTProvider,
                                  TTSProvider, VoiceBridge, VoiceError)
        # the skeleton must fail loudly when called
        import asyncio
        with pytest.raises(VoiceError):
            asyncio.run(STTProvider().transcribe(b""))
        with pytest.raises(VoiceError):
            asyncio.run(TTSProvider().synthesize("hi"))
        # no provider bound -> VoiceError, not silent pass-through
        with pytest.raises(VoiceError):
            asyncio.run(VoiceBridge().audio_to_inbound(b""))

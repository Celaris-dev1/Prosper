"""Phase 5 — outbox: the first irreversible domain, draft-only.

The goal loop can only CREATE drafts (reversible). Sending is an
explicit admin API step outside the loop; idempotent; cancellable
while still a draft.
"""
import pytest

from thrive.tools.native import NativeTools


@pytest.fixture()
def tools(svc):
    return NativeTools(svc.settings.data_dir, svc.memory,
                       settings=svc.settings, store=svc.store)


class TestDraftOnly:
    async def test_loop_creates_draft_never_sends(self, tools):
        r = await tools.send_notification("email", "hello world",
                                          recipient="a@b.c")
        assert r["drafted"] is True and r["status"] == "draft"
        row = tools.store.one("SELECT * FROM outbox WHERE id=?",
                              (r["id"],))
        assert row["status"] == "draft" and row["sent_at"] is None

    async def test_duplicate_content_is_idempotent(self, tools):
        a = await tools.send_notification("email", "same body")
        b = await tools.send_notification("email", "same body")
        assert b["drafted"] is False
        assert b["duplicate_of"] == a["id"]
        n = len(tools.store.query("SELECT * FROM outbox"))
        assert n == 1

    async def test_different_recipient_new_draft(self, tools):
        await tools.send_notification("email", "body",
                                      recipient="x@y.z")
        b = await tools.send_notification("email", "body",
                                          recipient="q@r.s")
        assert b["drafted"] is True


class TestSendGate:
    async def test_admin_send_flows_to_relay(self, svc, client, tools):
        r = await tools.send_notification("email", "dispatch me",
                                          recipient="a@b.c")
        res = client.post(f"/outbox/{r['id']}/send").json()
        assert res["status"] == "sent" and res["sent_by"]
        relay = svc.settings.data_dir / "workspace" / "sent.jsonl"
        assert relay.exists() and "dispatch me" in relay.read_text()

    async def test_send_is_idempotent(self, svc, client, tools):
        r = await tools.send_notification("email", "once only")
        client.post(f"/outbox/{r['id']}/send")
        again = client.post(f"/outbox/{r['id']}/send").json()
        assert again.get("resent") is False and again["status"] == "sent"
        relay = svc.settings.data_dir / "workspace" / "sent.jsonl"
        assert relay.read_text().count("once only") == 1

    def test_standard_operator_cannot_send(self, svc, tools):
        import asyncio
        from fastapi.testclient import TestClient
        from thrive.api.app import create_app
        admin = svc.store.one("SELECT * FROM operators WHERE "
                              "name='root'")
        svc.operators.create("std1", "standard", admin,
                             can_approve_physical=False)
        r = asyncio.run(tools.send_notification("email", "nope"))
        app = create_app(settings=svc.settings, services=svc)
        with TestClient(app) as c:
            tok = c.post("/auth/login", headers={
                "X-Admin-Token": app.state.admin_token}).json()["token"]
            # downgrade to the standard operator's session
            std = svc.store.one("SELECT * FROM operators WHERE "
                                "name='std1'")
            session = svc.operators.issue_session(std["id"])
            c.headers["Authorization"] = "Bearer " + session
            res = c.post(f"/outbox/{r['id']}/send")
            assert res.status_code == 403

    async def test_cancel_while_draft(self, svc, client, tools):
        r = await tools.send_notification("email", "cancel me")
        out = client.post(f"/outbox/{r['id']}/cancel").json()
        assert out["status"] == "cancelled"
        # cancelled cannot be sent
        assert client.post(
            f"/outbox/{r['id']}/send").status_code == 422

"""Live API verification: auth, goal lifecycle over HTTP, RBAC,
approval queue, identity, proactivity feed."""
import time

import pytest
from fastapi.testclient import TestClient


@pytest.fixture()
def client(svc):
    from thrive.api.app import create_app
    app = create_app(settings=svc.settings, services=svc)
    with TestClient(app) as c:
        r = c.post("/auth/login", headers={
            "X-Admin-Token": app.state.admin_token})
        c.headers["Authorization"] = "Bearer " + r.json()["token"]
        yield c


def wait_status(client, gid, want=("completed",), tries=100):
    for _ in range(tries):
        g = client.get(f"/goals/{gid}").json()
        if g["status"] in want:
            return g
        time.sleep(0.1)
    return client.get(f"/goals/{gid}").json()


class TestAuth:
    def test_health_public(self, client):
        r = client.get("/health")
        assert r.status_code == 200 and r.json()["ok"]

    def test_requires_bearer(self, svc):
        from thrive.api.app import create_app
        app = create_app(settings=svc.settings, services=svc)
        with TestClient(app) as c:
            assert c.get("/goals").status_code == 401
            assert c.get("/memory/search?q=x").status_code == 401

    def test_bad_token_rejected(self, client):
        r = client.get("/goals", headers={"Authorization":
                                          "Bearer nope"})
        assert r.status_code == 401

    def test_login_exchanges_bootstrap_token(self, svc):
        from thrive.api.app import create_app
        app = create_app(settings=svc.settings, services=svc)
        with TestClient(app) as c:
            r = c.post("/auth/login",
                       headers={"X-Admin-Token":
                                app.state.admin_token})
            assert r.status_code == 200 and "token" in r.json()
            tok = r.json()["token"]
            me = c.get("/operators/me", headers={
                "Authorization": f"Bearer {tok}"})
            assert me.status_code == 200

    def test_logout_revokes(self, svc):
        from thrive.api.app import create_app
        app = create_app(settings=svc.settings, services=svc)
        with TestClient(app) as c:
            tok = c.post("/auth/login", headers={
                "X-Admin-Token": app.state.admin_token}).json()["token"]
            h = {"Authorization": f"Bearer {tok}"}
            assert c.post("/auth/logout", headers=h).status_code == 200
            assert c.get("/goals", headers=h).status_code == 401


class TestGoalLifecycleOverHTTP:
    def test_research_goal_end_to_end(self, client):
        report_dir = client.app.state.services.settings.data_dir / \
            "workspace" / "reports"
        path = str(report_dir / "http_e2e.md")
        r = client.post("/goals", json={
            "description": "sleep memory consolidation spaced repetition",
            "domain": "research",
            "done_criteria": [{"type": "output_match", "path": path,
                               "contains": ["Citations"]}],
            "permission_tier": "act_reversible"})
        assert r.status_code == 201, r.text
        gid = r.json()["goal"]["id"]

        g = wait_status(client, gid)
        assert g["status"] == "completed"
        assert g["budget"]["spent_usd"] is not None

        trace = client.get(f"/goals/{gid}/trace").json()
        kinds = [s["kind"] for s in trace]
        assert "model_proposal" in kinds
        assert "policy_decision" in kinds
        assert "execution_result" in kinds
        assert "verification" in kinds

    def test_goal_requires_done_criteria(self, client):
        r = client.post("/goals", json={"description": "x",
                                        "done_criteria": []})
        assert r.status_code == 422

    def test_network_checkpoint_header_required(self, client):
        r = client.post("/goals", headers={"X-Confirm-Network": ""},
                        json={"description": "net research",
                              "domain": "research",
                              "resource_limits": {"network": True},
                              "done_criteria": [
                                  {"type": "human_confirm"}]})
        assert r.status_code == 428   # one-time checkpoint at creation
        r2 = client.post("/goals", headers={"X-Confirm-Network": "yes"},
                         json={"description": "net research ok",
                               "domain": "research",
                               "resource_limits": {"network": True},
                               "done_criteria": [
                                   {"type": "human_confirm"}]})
        assert r2.status_code in (201,)

    def test_cancel(self, client):
        r = client.post("/goals", json={
            "description": "cancel me", "domain": "general",
            "done_criteria": [{"type": "human_confirm"}]})
        gid = r.json()["goal"]["id"]
        assert client.post(f"/goals/{gid}/cancel").status_code == 200
        assert client.get(f"/goals/{gid}").json()["status"] == \
            "cancelled"


class TestRBACOverHTTP:
    def _std_client(self, client, name=None):
        import uuid
        r = client.post("/operators", json={
            "name": name or f"std-{uuid.uuid4().hex[:8]}",
            "role": "standard"}).json()
        op = r["operator"]
        c = TestClient(client.app)
        c.headers["Authorization"] = "Bearer " + r["token"]
        return op, c

    def test_admin_creates_standard_with_session(self, client):
        op, c = self._std_client(client)
        me = c.get("/operators/me").json()
        assert me["role"] == "standard"

    def test_non_admin_cannot_create_operators(self, client):
        _, c = self._std_client(client)
        r = c.post("/operators", json={"name": "sneaky",
                                       "role": "admin"})
        assert r.status_code == 403

    def test_restricted_is_read_only(self, client):
        op = client.post("/operators", json={
            "name": "reader", "role": "restricted"}).json()
        c = TestClient(client.app)
        c.headers["Authorization"] = "Bearer " + op["token"]
        assert c.get("/goals").status_code == 200          # can read
        assert c.post("/goals", json={
            "description": "nope",
            "done_criteria": [{"type": "human_confirm"}]
        }).status_code == 403                              # cannot create
        assert c.post("/approvals/xyz/approve").status_code == 403

    def test_object_level_authorization_on_goals(self, client):
        # standard user creates a goal; another standard user can't read it
        op1, c1 = self._std_client(client)
        op2, c2 = self._std_client(client)
        if op2["id"] == op1["id"]:
            pytest.skip("operator ids collided")
        r = c1.post("/goals", json={
            "description": "private research",
            "domain": "research",
            "done_criteria": [{"type": "human_confirm"}]})
        gid = r.json()["goal"]["id"]
        assert c1.get(f"/goals/{gid}").status_code == 200
        assert c2.get(f"/goals/{gid}").status_code == 403


class TestApprovalQueueOverHTTP:
    def test_queue_sorted_and_decidable(self, client, svc):
        # seed memory so the deterministic planner moves straight to
        # writing the report — at a path OUTSIDE the workspace, which
        # policy escalates to act_irreversible -> checkpoint required.
        svc.memory.add("seeded", "notify flow deep details about "
                       "approvals queue and channels, with plenty of "
                       "text to pass any length filter",
                       topic="research:notify flow",
                       tags=["web"], untrusted=True)
        r = client.post("/goals", json={
            "description": "notify flow", "domain": "research",
            "permission_tier": "act_physical",   # cap allows escalation
            "done_criteria": [{"type": "output_match",
                               "path": "/etc/thrive-must-not-write.md",
                               "contains": ["zzz"]}]})
        gid = r.json()["goal"]["id"]
        q = None
        for _ in range(60):
            q = [a for a in client.get("/approvals/queue").json()
                 if a["goal_id"] == gid]
            if q:
                break
            time.sleep(0.1)
        assert q, "expected pending approval"
        aid = q[0]["id"]
        assert q[0]["permission_tier"] == "act_irreversible"
        r = client.post(f"/approvals/{aid}/approve")
        assert r.status_code == 200 and \
            r.json()["status"] == "approved"
        hist = client.get("/approvals/history").json()
        assert any(a["id"] == aid for a in hist)
        # deny path on a fresh goal
        svc.memory.add("seeded2", "second notify flow run details, "
                       "longer content so retrieval picks it up and "
                       "the planner can use it",
                       topic="research:notify flow two",
                       tags=["web"], untrusted=True)
        r2 = client.post("/goals", json={
            "description": "notify flow two", "domain": "research",
            "permission_tier": "act_physical",
            "done_criteria": [{"type": "output_match",
                               "path": "/etc/thrive-denied.md",
                               "contains": ["zzz"]}]})
        gid2 = r2.json()["goal"]["id"]
        for _ in range(60):
            q2 = [a for a in client.get("/approvals/queue").json()
                  if a["goal_id"] == gid2]
            if q2:
                break
            time.sleep(0.1)
        assert client.post(f"/approvals/{q2[0]['id']}/deny")\
            .json()["status"] == "denied"
        import os
        assert not os.path.exists("/etc/thrive-denied.md")
        client.post(f"/goals/{gid}/cancel")
        client.post(f"/goals/{gid2}/cancel")


class TestIdentityAndProactivityHTTP:
    def test_identity_flow(self, client):
        r = client.post("/identity/facts", json={
            "category": "preference", "content": "I prefer dark mode"})
        assert r.status_code == 200
        facts = client.get("/identity/facts").json()
        assert any("dark mode" in f["content"] for f in facts)

    def test_proactivity_tick_and_verdict(self, client):
        now = client.put("/calendar/events", json={
            "title": "A", "start_ts": "2031-01-01T10:00:00+00:00",
            "end_ts": "2031-01-01T11:00:00+00:00"}).json()
        client.put("/calendar/events", json={
            "title": "B", "start_ts": "2031-01-01T10:30:00+00:00",
            "end_ts": "2031-01-01T11:30:00+00:00"})
        assert client.post("/proactivity/tick").status_code == 200
        feed = client.get("/proactivity/feed").json()
        assert feed, "conflict should fire into review feed"
        eid = feed[0]["id"]
        r = client.post(
            f"/proactivity/events/{eid}/verdict?verdict=correct")
        assert r.status_code == 200
        bad = client.post(
            f"/proactivity/events/{eid}/verdict?verdict=bananas")
        assert bad.status_code == 422

    def test_promotion_refused_without_bar(self, client):
        r = client.post("/proactivity/triggers/"
                        "calendar-conflict/promote")
        assert r.status_code == 403   # evidence bar unmet → refused


class TestMemoryAndSkillsHTTP:
    def test_memory_endpoints(self, client):
        hits = client.get("/memory/search?q=sleep memory").json()
        assert isinstance(hits, list)
        topics = client.get("/memory/topics").json()
        assert isinstance(topics, list)

    def test_sandbox_endpoint_contract(self, client):
        r = client.post("/sandbox/run", json={"code":
                                              "print('api sandbox')"})
        out = r.json()["result"]
        assert out["ok"] and "api sandbox" in out["stdout_tail"]

    def test_mcp_registration_quarantined(self, client):
        r = client.post("/mcp/servers", json={
            "server": "testmcp",
            "pinned_identity": "sha256:deadbeef",
            "tools": [{"name": "do_thing",
                       "baseline_tier": "act_reversible",
                       "schema_version": "1"}]})
        assert r.status_code == 200
        tools = [t for t in client.get("/tools").json()
                 if t["name"] == "mcp.testmcp.do_thing"]
        assert tools and tools[0]["quarantined"] == 1


class TestUI:
    def test_index_served(self, client):
        r = client.get("/")
        assert r.status_code == 200
        assert b"Thrive" in r.content

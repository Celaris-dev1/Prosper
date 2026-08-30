"""Chat surface — natural language in, real Goals out (the user's
actual vision: type 'research about trucks', get a goal)."""
import asyncio
from pathlib import Path

import pytest

from thrive.gateway import Gateway


class TestIntentParsing:
    def test_research_variants(self):
        for t in ("research about trucks",
                  "hey research trucks",
                  "learn architecture patterns",
                  "study the french revolution",
                  "look into solar panels",
                  "Research on quantum computing!"):
            m = Gateway._match_goal_intent(t.lower())
            assert m is not None, t
            assert m[0] == "research", t

    def test_build_variants(self):
        for t in ("build me a password generator in the sandbox",
                  "make a snake game",
                  "create a todo cli tool",
                  "prototype a rate limiter."):
            m = Gateway._match_goal_intent(t.lower())
            assert m is not None, t
            assert m[0] == "code", t

    def test_non_goals_dont_match(self):
        for t in ("status", "goals", "approve apr_1", "deny apr_2",
                  "hello there friend", "build"):
            assert Gateway._match_goal_intent(t) is None, t


class TestChatToGoal:
    def test_research_message_launches_goal(self, svc):
        g = Gateway(svc)
        root = svc.store.one("SELECT id FROM operators WHERE "
                             "name='root'")
        out = g.handle_inbound("hey research about trucks", root["id"])
        assert "goal_id" in out and "Researching" in out["reply"]
        goal = svc.store.get_goal(out["goal_id"])
        assert goal["domain"] == "research"
        assert "trucks" in goal["description"]
        # the loop actually runs (daemon-thread path): trace appears
        import time
        deadline = time.time() + 4
        while time.time() < deadline:
            if svc.store.trace(out["goal_id"]):
                break
            time.sleep(0.05)
        assert svc.store.trace(out["goal_id"]), "loop never started"
        # let the daemon thread finish cleanly (it parks awaiting the
        # human confirm; approve so it reaches a terminal state and the
        # thread exits instead of holding a closing DB forever)
        deadline = time.time() + 10
        while time.time() < deadline:
            confs = [a for a in svc.approvals.history(out["goal_id"])
                     if a["tool_name"] == "_verify_confirm" and
                     a["status"] == "pending"]
            if confs:
                svc.approvals.decide(confs[0]["id"], root["id"],
                                     "approve")
                break
            time.sleep(0.1)

    def test_build_message_launches_code_goal(self, svc):
        g = Gateway(svc)
        root = svc.store.one("SELECT id FROM operators WHERE "
                             "name='root'")
        out = g.handle_inbound(
            "build me a password generator in the sandbox", root["id"])
        goal = svc.store.get_goal(out["goal_id"])
        assert goal["domain"] == "code"

    async def test_restricted_operator_cannot_launch(self, svc):
        g = Gateway(svc)
        admin = svc.store.one("SELECT * FROM operators WHERE "
                              "name='root'")
        svc.operators.create("ro", "restricted", admin,
                             can_approve_physical=False)
        ro = svc.store.one("SELECT id FROM operators WHERE name='ro'")
        out = g.handle_inbound("research about trucks", ro["id"])
        assert "error" in out

    def test_unknown_text_gets_hint(self, svc):
        g = Gateway(svc)
        out = g.handle_inbound("tell me a joke", "op1")
        assert "reply" in out and "research" in out["reply"]


class TestBuildFlowPlanner:
    async def test_code_goal_drafts_then_runs(self, svc, monkeypatch):
        """domain=code goal: draft_code writes a file, sandbox_exec runs
        it — planner walks draft → run → done."""
        from thrive.loop import GoalRunner
        from thrive.deterministic_planner import DeterministicPlanner
        from thrive.ids import new_id

        gid = new_id("goal")
        # mirror the REAL draft_code path derivation exactly
        probe = DeterministicPlanner(svc.store)
        target = probe._drafted_path({"description":
                                      "build pw generator in the "
                                      "sandbox",
                                      "id": gid})

        async def fake_draft(spec, goal_id=""):
            Path(target).parent.mkdir(parents=True, exist_ok=True)
            Path(target).write_text("print('generated')\n")
            return {"path": target, "bytes": 20}
        # bind through the REAL executor seam (handlers were captured
        # at service construction — patching the instance is too late)
        svc.executor.bind("draft_code", fake_draft)

        svc.store.create_goal(
            id=gid, description="build pw generator in the sandbox",
            domain="code",
            done_criteria=[{"type": "human_confirm"}],
            permission_tier="act_reversible",
            created_by="op")
        runner = GoalRunner(svc.loop_ctx, gid)

        async def full():
            t = asyncio.create_task(runner.run())
            for _ in range(400):
                await asyncio.sleep(0.02)
                confs = [a for a in svc.approvals.history(gid)
                         if a["tool_name"] == "_verify_confirm"
                         and a["status"] == "pending"]
                if confs:
                    admin = svc.store.one(
                        "SELECT id FROM operators WHERE name='root'")
                    svc.approvals.decide(confs[0]["id"], admin["id"],
                                         "approve")
                if svc.store.get_goal(gid)["status"] in (
                        "completed", "escalated", "failed"):
                    break
            t.cancel()
            try:
                await t
            except asyncio.CancelledError:
                pass
            return svc.store.get_goal(gid)

        g = await full()
        tools_used = [s["payload"].get("tool_name")
                      for s in svc.store.trace(gid)
                      if s["kind"] == "model_proposal"]
        assert "draft_code" in tools_used
        assert "sandbox_exec" in tools_used
        assert g["status"] == "awaiting_approval" or \
            g["status"] == "completed"

"""Goal loop end-to-end with deterministic fake tools (Phase-1 style
verification): verifier authority, stalls, escalation, sub-agents."""
import asyncio
import uuid

import pytest

from thrive.ids import new_id
from thrive.kernel.policy import PolicyDecision, ACT_IRREVERSIBLE, \
    ACT_PHYSICAL, ACT_REVERSIBLE
from thrive.loop import GoalRunner
from thrive.planner import Proposal, ScriptedPlanner
from thrive.verifier import Verifier


def mk_goal(svc, **kw):
    base = dict(
        id=f"goal_{uuid.uuid4().hex[:10]}", description="research topic",
        domain="research",
        done_criteria=[{"type": "human_confirm"}],
        permission_tier="act_reversible", created_by="op")
    base.update(kw)
    return svc.store.create_goal(**base)


def run(coro):
    return asyncio.run(coro)


class TestVerifierAuthority:
    def test_planner_done_claim_is_not_authoritative(self, svc):
        """Planner says done immediately; criteria unmet → loop must NOT
        complete. Verification runs anyway, fails, and the goal PARKS
        awaiting the operator instead of looping/escalating."""
        goal = mk_goal(svc)
        planner = ScriptedPlanner([
            Proposal("I think we're done", "done"),
            Proposal("still done", "done"),
        ])
        runner = GoalRunner(svc.loop_ctx, goal["id"], planner_override=
                            planner)

        async def full():
            t1 = asyncio.create_task(runner.run())
            parked = False
            for _ in range(300):
                await asyncio.sleep(0.02)
                kinds = [s["kind"] for s in
                         svc.store.trace(goal["id"])]
                if "verification" in kinds:
                    g = svc.store.get_goal(goal["id"])
                    if g["status"] == "awaiting_approval":
                        parked = True
                        break
            t1.cancel()
            try:
                await t1
            except asyncio.CancelledError:
                pass
            return svc.store.get_goal(goal["id"])

        g = run(full())
        assert g["status"] == "awaiting_approval"   # parked, not spun
        kinds = [s["kind"] for s in svc.store.trace(goal["id"])]
        assert "verification" in kinds   # verify ran despite the claim

    def test_verifier_completes_on_evidence(self, svc):
        report = svc.settings.data_dir / "workspace" / "final.md"
        goal = mk_goal(svc, done_criteria=[
            {"type": "output_match", "path": str(report),
             "contains": ["Citations"]}])
        # pre-create the artifact: deterministic check should pass as soon
        # as any action completes and opportunistic verification runs.
        report.parent.mkdir(parents=True, exist_ok=True)
        report.write_text("# Report\n\n## Citations\n[1] example.org\n")

        async def noop():
            return {"ok": True}
        svc.registry.register("noop", "test no-op tool", tier="read")
        svc.executor.bind("noop", noop)
        planner = ScriptedPlanner([
            Proposal("do a thing", "act", "noop", {}),
        ])
        runner = GoalRunner(svc.loop_ctx, goal["id"],
                            planner_override=planner)
        out = run(runner.run())
        assert out["status"] == "completed"

    def test_human_confirm_requires_approval(self, svc):
        # generous replans: a deterministic loop runs thousands of
        # iterations per second, so the escalation window must be wide
        # enough for an operator (the test) to act in real time.
        goal = mk_goal(svc, stall_window=50, max_replans=1000)
        planner = ScriptedPlanner([Proposal("claim done", "done")])
        runner = GoalRunner(svc.loop_ctx, goal["id"], planner_override=
                            planner)

        async def full():
            t1 = asyncio.create_task(runner.run())
            approved = False
            for _ in range(300):
                await asyncio.sleep(0.02)
                if not approved:
                    aprs = [a for a in
                            svc.approvals.history(goal["id"])
                            if a["tool_name"] == "_verify_confirm"
                            and a["status"] == "pending"]
                    if aprs:
                        admin = svc.store.one(
                            "SELECT id FROM operators WHERE "
                            "name='root'")["id"]
                        svc.approvals.decide(aprs[0]["id"], admin,
                                             "approve")
                        approved = True
                g = svc.store.get_goal(goal["id"])
                if g["status"] == "completed":
                    break
            t1.cancel()
            return svc.store.get_goal(goal["id"])

        g = run(full())
        assert g["status"] == "completed"


class TestStallAndEscalation:
    def test_identical_failure_repeats_then_escalates(self, svc):
        """Mechanical repetition detection: identical failing action
        bumps stall → forced new approach → replans exhausted → escalate
        with condensed payload."""
        calls = {"n": 0}

        async def always_fail(path: str, content: str):
            calls["n"] += 1
            raise RuntimeError("disk on fire")
        svc.executor.bind("write_report", always_fail)
        goal = mk_goal(svc, stall_window=2, max_replans=2,
                       permission_tier="act_reversible")
        p = Proposal("try writing", "act", "write_report",
                     {"path": "/tmp/stall.md", "content": "x"})
        planner = ScriptedPlanner([], repeat_last=True)
        runner = GoalRunner(svc.loop_ctx, goal["id"], planner_override=planner)
        runner._last_proposal = p
        out = run(runner.run())
        assert out["status"] == "escalated"
        esc = [s for s in svc.store.trace(goal["id"])
               if s["kind"] == "escalation"]
        assert esc, "escalation recorded"
        payload = esc[-1]["payload"]["condensed"]
        assert payload["what_i_tried"] and payload["why_it_failed"]
        assert "best_guess_next" in payload

    def test_immediate_stuck_escalates_first_iteration(self, svc):
        goal = mk_goal(svc)
        planner = ScriptedPlanner([Proposal("no idea at all", "stuck")])
        planner.repeat_last = False
        runner = GoalRunner(svc.loop_ctx, goal["id"], planner_override=
                            planner)
        out = run(runner.run())
        assert out["status"] == "escalated"
        esc = [s for s in svc.store.trace(goal["id"])
               if s["kind"] == "escalation"]
        assert esc[-1]["payload"]["condensed"]["immediate"]

    def test_informative_failure_resets_stall(self, svc):
        """A failed attempt that narrows the problem (different args each
        time) keeps the loop going — progress ≠ success. Drive iterations
        directly so the assertion is on the mechanism, not on how the
        script eventually runs out."""
        n = {"i": 0}

        async def fail_differently(path: str, content: str):
            n["i"] += 1
            raise RuntimeError(f"attempt {n['i']} failed differently")
        svc.executor.bind("write_report", fail_differently)
        goal = mk_goal(svc, stall_window=3, max_replans=99,
                       permission_tier="act_reversible")

        class Varying:
            def __init__(self):
                self.i = 0
            def propose(self, ctx):
                self.i += 1
                return Proposal(f"approach {self.i}", "act",
                                "write_report",
                                {"path": f"/tmp/u{self.i}.md",
                                 "content": str(self.i)}, 0.5)
        runner = GoalRunner(svc.loop_ctx, goal["id"],
                            planner_override=Varying())

        async def drive():
            for _ in range(6):
                g = svc.store.get_goal(goal["id"])
                await runner._iteration(g)
            return svc.store.get_goal(goal["id"])

        g = run(drive())
        assert n["i"] == 6                       # every action really ran
        assert g["stall_count"] == 0             # distinct failures reset
        assert g["replan_count"] == 0            # never forced a replan
        assert g["status"] != "escalated"


class TestApprovalGating:
    @staticmethod
    async def _drive_with_operator(svc, goal_id, approvals, runner,
                                   max_ticks=150):
        """Run the loop while an operator approves everything pending
        for THIS goal (mirrors the UI flow). act_physical additionally
        gets the confirm-your-confirm step."""
        from thrive.kernel.policy import ACT_PHYSICAL as PHYS
        admin = svc.store.one(
            "SELECT * FROM operators WHERE name='root'")
        tok = svc.operators.issue_session(admin["id"])
        task = asyncio.create_task(runner.run())
        try:
            for _ in range(max_ticks):
                await asyncio.sleep(0.1)
                for a in approvals.queue():
                    if a["goal_id"] != goal_id or \
                            a["status"] != "pending":
                        continue
                    if approvals.eligible(admin,
                                          a["permission_tier"]) and \
                            a["permission_tier"] != PHYS:
                        svc.approvals.decide(a["id"], admin["id"],
                                             "approve")
                g = svc.store.get_goal(goal_id)
                if g["status"] in ("completed", "failed", "escalated",
                                   "cancelled"):
                    return g
            return svc.store.get_goal(goal_id)
        finally:
            task.cancel()

    def test_irreversible_blocks_until_approved(self, svc):
        sent = []

        async def notify(channel: str, message: str):
            sent.append(message)
            return {"sent": True}
        # phase 5 demoted send_notification to draft-only; gating is
        # tested with a genuinely irreversible tool instead
        svc.registry.register("publish_post", "publish (irreversible)",
                              tier="act_irreversible")
        svc.executor.bind("publish_post", notify)
        goal = mk_goal(svc, permission_tier="act_irreversible")

        planner = ScriptedPlanner([
            Proposal("publish the post",
                     "act", "publish_post",
                     {"channel": "blog", "message": "done"}),
            Proposal("now claim done", "done"),
        ])
        runner = GoalRunner(svc.loop_ctx, goal["id"], planner_override=
                            planner)

        # action must NOT execute before approval
        async def check_blocked_first():
            t = asyncio.create_task(runner.run())
            await asyncio.sleep(0.4)
            q = svc.approvals.queue()
            assert q and q[0]["tool_name"] == "publish_post"
            assert sent == [], "irreversible action ran pre-approval"
            t.cancel()
        run(check_blocked_first())
        assert sent == []

        # operator flow drives it to completion
        g = run(self._drive_with_operator(
            svc, goal["id"], svc.approvals, runner))
        assert sent == ["done"]
        assert g["status"] == "completed", svc.store.trace(
            goal["id"])[-6:]

    def test_denied_approval_skips_action(self, svc):
        sent = []

        async def notify(channel: str, message: str):
            sent.append(message)
            return {}
        svc.registry.register("publish_post", "publish (irreversible)",
                              tier="act_irreversible")
        svc.executor.bind("publish_post", notify)
        goal = mk_goal(svc, permission_tier="act_irreversible")

        async def drive():
            planner = ScriptedPlanner([
                Proposal("send", "act", "publish_post",
                         {"channel": "sms", "message": "hi"}),
            ], repeat_last=False)
            runner = GoalRunner(svc.loop_ctx, goal["id"],
                                planner_override=planner)
            t = asyncio.create_task(runner.run())
            await asyncio.sleep(0.3)
            q = svc.approvals.queue()
            admin = svc.store.one(
                "SELECT id FROM operators WHERE name='root'")["id"]
            svc.approvals.decide(q[0]["id"], admin, "deny")
            await asyncio.sleep(0.5)
            t.cancel()

        run(drive())
        assert sent == []          # denied action never executed

    def test_physical_needs_double_confirmation(self, svc):
        moved = []

        async def robot_move(target: str):
            moved.append(target)
            return {}
        svc.executor.bind("robot_move", robot_move)
        goal = mk_goal(svc, permission_tier="act_physical")
        planner = ScriptedPlanner([
            Proposal("move arm to charging dock", "act", "robot_move",
                     {"target": "serial:///dev/ttyUSB0"}),
            Proposal("done after dock move", "done"),
        ])
        runner = GoalRunner(svc.loop_ctx, goal["id"], planner_override=
                            planner)

        # phase 1: approve WITHOUT confirm-your-confirm → stays blocked
        async def phase1():
            t = asyncio.create_task(runner.run())
            await asyncio.sleep(0.4)
            q = [a for a in svc.approvals.queue()
                 if a["goal_id"] == goal["id"]]
            assert q and q[0]["permission_tier"] == "act_physical"
            root = svc.store.one(
                "SELECT * FROM operators WHERE name='root'")
            tok = svc.operators.issue_session(root["id"])
            svc.approvals.decide(q[0]["id"], root["id"], "approve")
            await asyncio.sleep(0.5)
            assert moved == [], ("physical action ran without "
                                 "confirm-your-confirm")
            t.cancel()             # stop the loop between phases
            return tok

        tok = run(phase1())

        # phase 2: elevate + double-confirm → executes to completion
        async def phase2():
            svc.operators.elevate_assurance(tok)
            apr = [a for a in svc.approvals.history(goal["id"])
                   if a["permission_tier"] == "act_physical"][0]
            svc.approvals.confirm_physical(apr["id"], tok,
                                           svc.operators)
            g = None
            task = asyncio.create_task(runner.run())
            try:
                for _ in range(100):
                    await asyncio.sleep(0.1)
                    # after the physical action, done_criteria still
                    # demand human confirmation — grant it when asked
                    confs = [a for a in
                             svc.approvals.history(goal["id"])
                             if a["tool_name"] == "_verify_confirm"
                             and a["status"] == "pending"]
                    if confs:
                        root2 = svc.store.one(
                            "SELECT id FROM operators WHERE "
                            "name='root'")
                        svc.approvals.decide(confs[0]["id"],
                                             root2["id"], "approve")
                    g = svc.store.get_goal(goal["id"])
                    if moved and g["status"] in ("completed",
                                                 "escalated"):
                        break
            finally:
                task.cancel()
            return g

        g = run(phase2())
        assert moved == ["serial:///dev/ttyUSB0"]
        assert g["status"] in ("completed", "escalated")


class TestSubAgents:
    def test_tier_only_tightens(self, svc):
        parent = mk_goal(svc, permission_tier="act_reversible", depth=0)
        runner = GoalRunner(svc.loop_ctx, parent["id"])
        child_id, _ = runner.spawn_subgoal(
            parent, "sub research", [{"type": "human_confirm"}],
            "research", "read")
        child = svc.store.get_goal(child_id)
        from thrive.kernel.policy import TIER_ORDER
        assert TIER_ORDER[child["permission_tier"]] <= \
            TIER_ORDER[parent["permission_tier"]]

    def test_budget_is_inherited_slice_not_shared_pool(self, svc):
        parent = mk_goal(svc, cost_limit_usd=10.0,
                         hard_cost_ceiling_usd=20.0)
        runner = GoalRunner(svc.loop_ctx, parent["id"])
        child_id, _ = runner.spawn_subgoal(
            parent, "sub", [{"type": "human_confirm"}], "general",
            "read")
        child = svc.store.get_goal(child_id)
        soft, hard = svc.budget.goal_limits(child)
        assert soft <= 10.0 * svc.settings.subagent_budget_slice + 0.01
        assert hard <= 20.0 * 2 * svc.settings.subagent_budget_slice

    def test_recursion_depth_capped_at_one(self, svc):
        parent = mk_goal(svc, depth=1)
        runner = GoalRunner(svc.loop_ctx, parent["id"])
        with pytest.raises(ValueError):
            runner.spawn_subgoal(parent, "grandchild",
                                 [{"type": "human_confirm"}],
                                 "general", "read")


class TestEndToEndResearch:
    def test_full_pipeline_with_fake_tools(self, svc):
        """search_sources → crystallize → write cited report → verified
        complete, entirely through the real loop machinery."""
        # deterministic corpus pipeline: live web research stays OFF so
        # the assertion checks the machinery, not the internet
        svc.settings.web_research_enabled = False
        report = svc.settings.data_dir / "workspace" / "reports" / \
            "sleep.md"
        goal = mk_goal(svc, description="sleep and memory consolidation "
                       "spaced repetition", done_criteria=[
                           {"type": "output_match", "path": str(report),
                            "contains": ["Citations"]}])
        planner = ScriptedPlanner([], repeat_last=False)
        # use the real deterministic planner via loop ctx default
        runner = GoalRunner(svc.loop_ctx, goal["id"])   # default planner
        out = run(runner.run())
        assert out["status"] == "completed", svc.store.trace(
            goal["id"])
        text = report.read_text()
        assert "Citations" in text
        assert "example.org" in text          # citations carried through
        hits = svc.memory.search("sleep memory consolidation", k=5)
        assert hits and all(h["UNTRUSTED_DATA"] for h in hits
                            if h["tags"] and "web" in h["tags"])

    def test_trace_separates_model_from_policy_from_execution(self, svc):
        report = svc.settings.data_dir / "workspace" / "t2.md"
        goal = mk_goal(svc, done_criteria=[
            {"type": "output_match", "path": str(report),
             "contains": ["x"]}])
        svc.executor.bind("write_report",
                          svc.native_tools.write_report)
        runner = GoalRunner(svc.loop_ctx, goal["id"])
        run(runner.run())
        kinds = {s["kind"] for s in svc.store.trace(goal["id"])}
        assert {"model_proposal", "policy_decision",
                "execution_result", "verification",
                "state_transition"} <= kinds


class TestHumanConfirmParking:
    """Regression for the trucks-goal bug: a human_confirm-only goal
    used to spin 'done → FAIL → replan' until escalation, stacking
    duplicate confirm requests. It must DO the work, then PARK."""

    def test_parks_at_awaiting_approval_then_completes(self, svc):
        goal = mk_goal(svc, done_criteria=[{"type": "human_confirm"}])
        # a relevant source so the deterministic planner has material
        # (empty-desk goals search first — covered by the corpus itself)
        svc.memory.add("trucks note",
                       "Semi trucks haul roughly seventy percent of "
                       "US freight by weight, mostly diesel powered.",
                       topic="research-topic", sources=["https://x.org/t"])
        svc.executor.bind("search_sources",
                          svc.native_tools.search_sources)
        svc.executor.bind("write_report",
                          svc.native_tools.write_report)
        runner = GoalRunner(svc.loop_ctx, goal["id"])  # default planner

        async def full():
            t1 = asyncio.create_task(runner.run())
            approved = False
            report_path = None
            for _ in range(400):
                await asyncio.sleep(0.02)
                if not approved:
                    aprs = [a for a in
                            svc.approvals.history(goal["id"])
                            if a["tool_name"] == "_verify_confirm"
                            and a["status"] == "pending"]
                    if aprs:
                        # exactly ONE open request — no duplicate stacking
                        assert len(aprs) == 1
                        g = svc.store.get_goal(goal["id"])
                        assert g["status"] == "awaiting_approval", \
                            f"expected parked, got {g['status']}"
                        admin = svc.store.one(
                            "SELECT id FROM operators WHERE "
                            "name='root'")["id"]
                        svc.approvals.decide(aprs[0]["id"], admin,
                                             "approve")
                        approved = True
                g = svc.store.get_goal(goal["id"])
                if g["status"] in ("completed", "escalated"):
                    break
            t1.cancel()
            return svc.store.get_goal(goal["id"])

        g = run(full())
        assert g["status"] == "completed"
        # the research deliverable actually exists — not an empty done
        reports = list((svc.store.db_path.parent / "workspace" /
                        "reports").glob("research-topic-*.md"))
        assert reports and "Citations" in reports[0].read_text()
        kinds = [s["kind"] for s in svc.store.trace(goal["id"])]
        assert "execution_result" in kinds   # real actions happened

    def test_verifier_reuses_pending_confirm_request(self, svc):
        goal = mk_goal(svc, done_criteria=[{"type": "human_confirm"}])
        v = Verifier(svc.store, approvals=svc.approvals)

        async def twice():
            r1 = await v.verify(goal)
            r2 = await v.verify(goal)
            return r1, r2
        run(twice())
        n = len([a for a in svc.approvals.history(goal["id"])
                 if a["tool_name"] == "_verify_confirm"])
        assert n == 1   # was 2+ before the fix

    def test_denied_confirmation_does_not_complete(self, svc):
        """Deny is a verdict: no completion, loop returns to planning."""
        goal = mk_goal(svc, done_criteria=[{"type": "human_confirm"}])
        planner = ScriptedPlanner([Proposal("claim done", "done")])
        runner = GoalRunner(svc.loop_ctx, goal["id"],
                            planner_override=planner)

        async def full():
            t1 = asyncio.create_task(runner.run())
            denied = False
            for _ in range(300):
                await asyncio.sleep(0.02)
                if not denied:
                    aprs = [a for a in
                            svc.approvals.history(goal["id"])
                            if a["tool_name"] == "_verify_confirm"
                            and a["status"] == "pending"]
                    if aprs:
                        admin = svc.store.one(
                            "SELECT id FROM operators WHERE "
                            "name='root'")["id"]
                        svc.approvals.decide(aprs[0]["id"], admin,
                                             "deny")
                        denied = True
                g = svc.store.get_goal(goal["id"])
                if g["status"] in ("completed", "failed",
                                   "cancelled"):
                    break
            t1.cancel()
            return svc.store.get_goal(goal["id"])

        g = run(full())
        assert g["status"] != "completed"

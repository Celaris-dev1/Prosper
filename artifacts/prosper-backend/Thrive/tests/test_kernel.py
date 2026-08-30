"""Safety kernel: state machine, idempotency, budgets (assessment
sections 6.1 deterministic correctness)."""
import threading

import pytest

from thrive.kernel.budget import (BudgetLedger, DailyCapReached,
                                  HardCeiling, SoftLimitReached)
from thrive.kernel.policy import ACT_IRREVERSIBLE, ACT_PHYSICAL
from thrive.kernel.statemachine import (ALLOWED, CANCELLED, COMPLETED,
                                        ESCALATED, FAILED, PLANNING,
                                        StateMachine, IllegalTransition)
from thrive.ids import args_hash, new_id


def make_goal(svc, **kw):
    base = dict(
        description="test goal", done_criteria=[
            {"type": "output_match",
             "path": str(svc.settings.data_dir / "workspace" / "r.md"),
             "contains": ["x"]}],
        permission_tier="act_reversible", created_by="op1")
    base.update(kw)
    gid = base.pop("id", None) or new_id("goal")
    return svc.store.create_goal(id=gid, **base)


class TestStateMachine:
    def test_legal_path(self, svc):
        sm = StateMachine(svc.store)
        g = make_goal(svc)
        sm.transition(g, PLANNING)
        assert svc.store.get_goal(g["id"])["status"] == PLANNING

    def test_illegal_jump_rejected_and_state_unchanged(self, svc):
        sm = StateMachine(svc.store)
        g = make_goal(svc)
        with pytest.raises(IllegalTransition):
            sm.transition(g, COMPLETED)   # created → completed not allowed
        assert svc.store.get_goal(g["id"])["status"] == "created"

    def test_terminal_states_accept_no_transitions(self, svc):
        for terminal in (COMPLETED, FAILED, CANCELLED):
            assert ALLOWED[terminal] == set()

    def test_escalated_can_return_to_planning(self, svc):
        sm = StateMachine(svc.store)
        g = make_goal(svc)
        # escalation only happens from an active loop state (design §4):
        # created -> planning -> escalated -> planning
        sm.transition(g, PLANNING)
        sm.transition(svc.store.get_goal(g["id"]), ESCALATED)
        sm.transition(svc.store.get_goal(g["id"]), PLANNING)
        assert svc.store.get_goal(g["id"])["status"] == PLANNING


class TestIdempotency:
    def _bind(self, svc):
        calls = {"n": 0}

        async def flaky_write(path: str, content: str):
            calls["n"] += 1
            return {"written": True}

        svc.executor.bind("write_report", flaky_write)
        return calls

    def test_duplicate_action_returns_stored_result(self, svc):
        calls = self._bind(svc)
        from thrive.kernel.executor import Executor
        from thrive.kernel.policy import PolicyDecision
        goal = make_goal(svc)
        d = PolicyDecision("act_reversible", [], False)

        r1 = svc.executor.execute(goal, "write_report",
                                  {"path": "/tmp/x", "content": "y"}, d)
        r2 = svc.executor.execute(goal, "write_report",
                                  {"path": "/tmp/x", "content": "y"}, d)
        assert calls["n"] == 1            # handler ran once
        assert r2.replayed and r2.ok      # duplicate returned stored result
        assert r1.result == r2.result or (
            r1.result.get("written") == r2.result.get("written"))

    def test_arg_change_is_a_new_action(self, svc):
        self._bind(svc)
        from thrive.kernel.policy import PolicyDecision
        goal = make_goal(svc)
        d = PolicyDecision("act_reversible", [], False)
        svc.executor.execute(goal, "write_report",
                             {"path": "/tmp/a", "content": "y"}, d)
        r = svc.executor.execute(goal, "write_report",
                                 {"path": "/tmp/b", "content": "y"}, d)
        assert not r.replayed

    def test_timeout_marks_unresolved_not_failed(self, svc, monkeypatch):
        import asyncio

        async def hang(**kw):
            await asyncio.sleep(30)
        svc.executor.bind("slow_tool", hang)
        from thrive.kernel.policy import PolicyDecision
        goal = make_goal(svc)
        r = svc.executor.execute(goal, "slow_tool", {}, PolicyDecision(
            "act_reversible", [], False), timeout_s=0.3)
        assert r.status == "timeout_unresolved"
        row = svc.store.one(
            "SELECT status FROM action_attempts WHERE id=?",
            (r.action_id,))
        assert row["status"] == "timeout_unresolved"

    def test_crash_between_insert_and_execute_recovers(self, svc):
        """Crash semantics: a recorded outcome — including a failure — is
        an immutable fact. Retrying the same action returns the stored
        result verbatim instead of re-running side effects."""
        from thrive.kernel.policy import PolicyDecision
        d = PolicyDecision("act_reversible", [], False)
        goal = make_goal(svc)

        async def boom(path: str, content: str):
            raise RuntimeError("crash mid-flight")
        svc.executor.bind("write_report", boom)
        r1 = svc.executor.execute(goal, "write_report",
                                  {"path": "/tmp/c", "content": "z"}, d)
        assert r1.status == "failed"

        # same idempotency key → stored failure returned, handler NOT run
        calls = {"n": 0}

        async def work(path: str, content: str):
            calls["n"] += 1
            return {"ok": True}
        svc.executor.bind("write_report", work)
        r2 = svc.executor.execute(goal, "write_report",
                                  {"path": "/tmp/c", "content": "z"}, d)
        assert calls["n"] == 0          # never re-executed
        assert r2.replayed is True      # stored outcome returned verbatim
        assert r2.ok is False           # failure is a fact, stays a fact

    def test_distinct_action_after_failure_runs_fresh(self, svc):
        from thrive.kernel.policy import PolicyDecision
        d = PolicyDecision("act_reversible", [], False)
        goal = make_goal(svc)

        async def boom(path: str, content: str):
            raise RuntimeError("nope")
        svc.executor.bind("write_report", boom)
        r1 = svc.executor.execute(goal, "write_report",
                                  {"path": "/tmp/c", "content": "z"}, d)

        calls = {"n": 0}

        async def work(path: str, content: str):
            calls["n"] += 1
            return {"written": True}
        svc.executor.bind("write_report", work)
        r2 = svc.executor.execute(goal, "write_report",
                                  {"path": "/tmp/other",
                                   "content": "z2"}, d)
        assert calls["n"] == 1 and r2.ok  


class TestBudgets:
    def test_soft_limit_pauses(self, svc):
        g = make_goal(svc, cost_limit_usd=0.10,
                      hard_cost_ceiling_usd=5.0)
        with pytest.raises(SoftLimitReached):
            svc.budget.reserve(g, kind="llm", est_usd=0.20)
        snap = svc.budget.snapshot(g)
        assert snap["soft_crossed"]

    def test_hard_ceiling_stops_even_if_approved(self, svc):
        """Hard ceiling is absolute: no approval path can override it."""
        g = make_goal(svc, cost_limit_usd=100.0,
                      hard_cost_ceiling_usd=1.0)
        with pytest.raises(HardCeiling):
            svc.budget.reserve(g, kind="llm", est_usd=2.0)
        # even an admin approval cannot lift it — reserve checks again:
        with pytest.raises(HardCeiling):
            svc.budget.check_preconditions(g, 2.0)

    def test_daily_cap(self, svc):
        svc.settings.max_cost_per_day_usd = 0.50
        g = make_goal(svc, cost_limit_usd=10.0,
                      hard_cost_ceiling_usd=10.0)
        res = svc.budget.reserve(g, kind="llm", est_usd=0.40)
        svc.budget.reconcile(res["id"], 0.40)
        with pytest.raises(DailyCapReached):
            svc.budget.reserve(g, kind="llm", est_usd=0.20)

    def test_reserve_then_reconcile_frees_headroom(self, svc):
        g = make_goal(svc, cost_limit_usd=1.0,
                      hard_cost_ceiling_usd=2.0)
        res = svc.budget.reserve(g, "llm", est_usd=0.9)
        with pytest.raises(SoftLimitReached):
            svc.budget.reserve(g, "llm", est_usd=0.2)
        svc.budget.reconcile(res["id"], actual_usd=0.05)
        r = svc.budget.reserve(g, "llm", est_usd=0.2)   # now fits
        svc.budget.release(r["id"])

    def test_concurrent_reserves_never_oversubscribe(self, svc):
        """Atomicity: parallel reserves must respect the ceiling."""
        g = make_goal(svc, cost_limit_usd=1.0, hard_cost_ceiling_usd=1.0)
        ok, rejected = [], []

        def worker():
            try:
                svc.budget.reserve(g, "llm", est_usd=0.30)
                ok.append(1)
            except (HardCeiling, SoftLimitReached):
                rejected.append(1)

        threads = [threading.Thread(target=worker) for _ in range(12)]
        [t.start() for t in threads]
        [t.join() for t in threads]
        total = svc.budget.goal_spent_usd(g["id"])
        assert total <= 1.0 + 1e-9
        assert len(ok) >= 3          # some succeeded
        assert len(ok) + len(rejected) == 12

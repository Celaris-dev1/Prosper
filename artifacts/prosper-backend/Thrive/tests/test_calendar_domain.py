"""Phase 5 domain #2 — calendar mutations (irreversible, checkpointed)
plus the chat 'schedule X' intent."""
import asyncio

import pytest

from thrive.deterministic_planner import DeterministicPlanner
from thrive.gateway import Gateway


class TestWhenParser:
    def test_tomorrow_at_3pm(self):
        out = DeterministicPlanner.parse_when(
            "schedule dentist tomorrow at 3pm")
        assert out is not None
        start, end = out
        assert "T15:00" in start and "T16:00" in end

    def test_today_9(self):
        out = DeterministicPlanner.parse_when("put standup today at 9")
        assert out and "T09:00" in out[0]

    def test_iso_datetime(self):
        out = DeterministicPlanner.parse_when(
            "2026-09-01T14:30 review")
        assert out and start_is(out, "2026-09-01T14:30")

    def test_unparseable_returns_none(self):
        assert DeterministicPlanner.parse_when("sometime soon") is None


def start_is(out, prefix):
    return out[0].startswith(prefix)


class TestScheduleFlow:
    async def test_checkpointed_calendar_create(self, svc):
        """chat -> schedule goal -> calendar_create proposal MUST hit
        the approval checkpoint before the event exists; approving
        creates it; final human confirm completes."""
        g = Gateway(svc)
        root = svc.store.one("SELECT * FROM operators WHERE "
                             "name='root'")
        out = g.handle_inbound("schedule dentist tomorrow at 3pm",
                               root["id"])
        gid = out["goal_id"]
        from thrive.loop import GoalRunner
        runner = GoalRunner(svc.loop_ctx, gid)

        approved = {"cal": False, "done": False}
        for _ in range(500):
            await asyncio.sleep(0.02)
            q = svc.approvals.queue()
            for a in q:
                if a["goal_id"] != gid:
                    continue
                admin = svc.store.one(
                    "SELECT id FROM operators WHERE name='root'")["id"]
                svc.approvals.decide(a["id"], admin, "approve")
                if a["tool_name"] == "calendar_create":
                    approved["cal"] = True
            ev = svc.store.one(
                "SELECT * FROM calendar_events WHERE title LIKE "
                "'%dentist%'")
            if ev:
                approved["done"] = True
                break
        for t in list(svc._tasks.values()):
            t.cancel()
        # event only exists AFTER its checkpoint was approved
        assert approved["cal"], "checkpoint never surfaced"
        assert approved["done"], "event never created post-approval"
        row = svc.store.one("SELECT * FROM calendar_events WHERE title "
                            "LIKE '%dentist%'")
        assert row["start_ts"][11:16] == "15:00"
        assert row["source"] == "thrive"

    def test_calendar_tool_blocked_without_store(self, svc):
        import asyncio
        from thrive.tools.native import NativeTools
        bare = NativeTools(svc.settings.data_dir)
        with pytest.raises(RuntimeError):
            asyncio.run(bare.calendar_create("x", "2026-01-01T10:00",
                                             "2026-01-01T11:00"))

    def test_move_unknown_event_raises(self, svc):
        import asyncio
        with pytest.raises(ValueError):
            asyncio.run(svc.native_tools.calendar_move(
                "cal_nope", "2026-01-01T10:00"))


class TestChatScheduleIntent:
    def test_matches_with_valid_time(self):
        m = Gateway._match_goal_intent(
            "schedule dentist tomorrow at 3pm".lower())
        assert m == ("schedule", "dentist tomorrow at 3pm")

    def test_requires_parseable_when(self):
        # no time in text -> not a schedule intent (falls through)
        m = Gateway._match_goal_intent(
            "schedule a party sometime".lower())
        assert m is None

    def test_research_still_wins_over_put(self):
        m = Gateway._match_goal_intent(
            "research about trucks".lower())
        assert m[0] == "research"

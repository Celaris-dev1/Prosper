"""PostgreSQL backend integration test (assessment 2.2).

Runs only when a Postgres server is reachable via THRIVE_TEST_PG_DSN
(defaults to the private cluster used during development). Skips
cleanly otherwise — SQLite remains the default backend.
"""
import os
import sys
from pathlib import Path

import pytest

DSN = os.environ.get(
    "THRIVE_TEST_PG_DSN",
    "host=/tmp/opencode/pg port=5433 dbname=thrive_test user=prosper")


def _pg_available() -> bool:
    try:
        import psycopg2  # noqa: F401
    except ImportError:
        return False
    try:
        import psycopg2
        conn = psycopg2.connect(DSN)
        conn.close()
        return True
    except Exception:
        return False


pytestmark = pytest.mark.skipif(
    not _pg_available(), reason="no reachable Postgres test server")


@pytest.fixture()
def pg_services(tmp_path):
    from thrive.config import Settings
    from thrive.services import Services
    import shutil
    shutil.rmtree(tmp_path / "data", ignore_errors=True)
    s = Settings(data_dir=tmp_path / "data",
                 bootstrap_admin_token="t", db_backend="postgres",
                 db_dsn=DSN)
    s.ensure_dirs()
    svc = Services(s)
    svc.store.execute(
        "TRUNCATE goals, operators, audit_events, goal_steps, "
        "approval_requests, memory_items, trigger_events, "
        "action_attempts, outbox CASCADE")
    admin = svc.operators.bootstrap()
    yield svc, admin


class TestPgStore:
    def test_full_goal_loop_completes_on_postgres(self, pg_services):
        import asyncio
        svc, admin = pg_services
        gid = "goal_pg_integration"
        svc.store.create_goal(
            id=gid, description="research trucks", domain="research",
            done_criteria=[{"type": "human_confirm"}],
            permission_tier="act_reversible", created_by=admin["id"])

        async def go():
            from thrive.loop import GoalRunner
            t = asyncio.create_task(GoalRunner(svc.loop_ctx, gid).run())
            status = None
            for _ in range(600):
                await asyncio.sleep(0.05)
                confs = [a for a in svc.approvals.history(gid)
                         if a["tool_name"] == "_verify_confirm" and
                         a["status"] == "pending"]
                if confs:
                    svc.approvals.decide(confs[0]["id"], admin["id"],
                                         "approve")
                status = svc.store.get_goal(gid)["status"]
                if status in ("completed", "escalated", "failed"):
                    break
            t.cancel()
            try:
                await t
            except asyncio.CancelledError:
                pass
            return status

        assert asyncio.run(go()) == "completed"

    def test_outbox_draft_and_send_on_postgres(self, pg_services):
        import asyncio
        svc, _ = pg_services
        tools = svc.native_tools
        r = asyncio.run(tools.send_notification("email", "pg body",
                                                recipient="a@b.c"))
        assert r["drafted"]
        dup = asyncio.run(tools.send_notification("email", "pg body",
                                                  recipient="a@b.c"))
        assert dup["drafted"] is False       # idempotency holds on pg
        row = svc.store.one("SELECT * FROM outbox WHERE id=?",
                            (r["id"],))
        assert row["status"] == "draft"

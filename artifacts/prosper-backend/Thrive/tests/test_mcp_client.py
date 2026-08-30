"""Phase 4b — read-only MCP boundary over REAL stdio (assessment 2.9).

Uses a genuine FastMCP server process (tests/fixtures/demo_mcp_server.py)
so discovery, quarantine, review, and tool calls run against actual MCP
protocol — the same one Hermes's client speaks.
"""
import sys
from pathlib import Path

import pytest

SERVER = str(Path(__file__).parent / "fixtures" / "demo_mcp_server.py")


@pytest.fixture()
async def connected(svc):
    summary = await svc.mcp.connect("demo", sys.executable, [SERVER])
    yield svc, summary
    await svc.mcp.disconnect("demo")


async def _call(svc, tool_name, args):
    handler = svc.executor._handlers[tool_name]
    return await handler(**args)


class TestDiscoveryAndQuarantine:
    async def test_connect_discovers_and_quarantines(self, connected):
        svc, summary = connected
        assert len(summary["registered"]) == 2
        for name in summary["registered"]:
            row = svc.registry.get(name)
            assert row["source"] == "mcp"
            assert row["quarantined"] == 1 and row["enabled"] == 0
        assert summary["identity"]        # pinned

    async def test_quarantined_tools_invisible_to_planner(self,
                                                          connected):
        svc, _ = connected
        names = {t["name"] for t in svc.registry.visible_to_planner()}
        assert not any(n.startswith("mcp.demo.") for n in names)

    async def test_policy_denies_mcp_even_if_rogue_enabled(self,
                                                           connected):
        # simulate an enable that skips review: policy must still
        # refuse because read_only was never set by an admin verdict
        from thrive.kernel.policy import PolicyDenied, PolicyEngine
        svc, _ = connected
        name = "mcp.demo.echo"
        svc.registry.set_enabled(name, True)
        svc.registry.set_quarantined(name, False)
        engine = PolicyEngine(svc.store, svc.settings)
        with pytest.raises(PolicyDenied):
            engine.evaluate(name, {"text": "hi"})


class TestReviewGate:
    async def test_non_admin_cannot_review(self, connected):
        svc, _ = connected
        with pytest.raises(PermissionError):
            svc.mcp.review_tool("mcp.demo.echo", {"role": "standard"},
                                enable=True)

    async def test_read_only_tool_enabled_then_called(self, connected):
        svc, _ = connected
        admin = svc.store.one(
            "SELECT * FROM operators WHERE name='root'")
        row = svc.mcp.review_tool("mcp.demo.echo", admin, enable=True)
        assert row["enabled"] == 1 and row["quarantined"] == 0 \
            and row["read_only"] == 1
        names = {t["name"] for t in svc.registry.visible_to_planner()}
        assert "mcp.demo.echo" in names
        res = await _call(svc, "mcp.demo.echo", {"text": "hello"})
        assert res["is_error"] is False
        assert res["texts"] == ["echo:hello"]

    async def test_write_capable_tool_stays_disabled(self, connected):
        """The demo 'risky_delete' tool can be reviewed-disabled but its
        registry row keeps read_only=0 → policy refuses any call even
        if someone force-enables the row. Structural, not procedural."""
        from thrive.kernel.policy import PolicyDenied, PolicyEngine
        svc, _ = connected
        admin = svc.store.one(
            "SELECT * FROM operators WHERE name='root'")
        row = svc.mcp.review_tool("mcp.demo.risky_delete", admin,
                                  enable=False)
        assert row["enabled"] == 0
        # force-enable to prove POLICY still blocks write-capable MCP
        svc.registry.set_enabled("mcp.demo.risky_delete", True)
        svc.registry.set_quarantined("mcp.demo.risky_delete", False)
        engine = PolicyEngine(svc.store, svc.settings)
        with pytest.raises(PolicyDenied):
            engine.evaluate("mcp.demo.risky_delete", {"path": "/x"})


class TestLifecycle:
    async def test_double_connect_rejected(self, connected):
        svc, _ = connected
        with pytest.raises(ValueError):
            await svc.mcp.connect("demo", sys.executable, [SERVER])

    async def test_disconnect_requarantines(self, connected):
        svc, _ = connected
        admin = svc.store.one(
            "SELECT * FROM operators WHERE name='root'")
        svc.mcp.review_tool("mcp.demo.echo", admin, enable=True)
        out = await svc.mcp.disconnect("demo")
        assert "mcp.demo.echo" in out["tools_requarantined"]
        row = svc.registry.get("mcp.demo.echo")
        assert row["quarantined"] == 1 and row["enabled"] == 0

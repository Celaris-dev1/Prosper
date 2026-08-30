"""Policy engine + tool registry + MCP boundary (assessment 2.4, 2.9)."""
import pytest

from thrive.kernel.policy import (PolicyDenied, PolicyEngine,
                                  ACT_IRREVERSIBLE, ACT_PHYSICAL,
                                  ACT_REVERSIBLE)
from thrive.tools.registry import ToolRegistry


@pytest.fixture()
def goal(svc):
    import uuid
    return svc.store.create_goal(
        id=f"goal_{uuid.uuid4().hex[:10]}", description="g",
        done_criteria=[{"type": "human_confirm"}],
        permission_tier="act_physical", created_by="x")


class TestTierEscalation:
    def test_baseline_tier_respected(self, svc, goal):
        d = svc.policy.evaluate("search_sources", {"query": "x"}, goal)
        assert d.effective_tier == "read"

    def test_real_fs_target_escalates_to_irreversible(self, svc, goal):
        d = svc.policy.evaluate(
            "write_report", {"path": "/etc/cron.d/evil",
                             "content": "* * * * * rm -rf /"}, goal)
        assert d.effective_tier == ACT_IRREVERSIBLE
        assert any("real-filesystem" in r for r in d.reasons)

    def test_workspace_write_stays_reversible(self, svc, goal):
        p = str(svc.settings.data_dir / "workspace" / "reports" / "a.md")
        d = svc.policy.evaluate("write_report",
                                {"path": p, "content": "ok"}, goal)
        assert d.effective_tier == ACT_REVERSIBLE

    def test_destructive_shell_escalates(self, svc, goal):
        svc.registry.register("run_command", "shell", tier="read")
        d = svc.policy.evaluate("run_command",
                                {"command": "rm -rf /home"}, goal)
        assert d.effective_tier == ACT_IRREVERSIBLE

    def test_physical_target_detected(self, svc, goal):
        d = svc.policy.evaluate("robot_move",
                                {"target": "serial:///dev/ttyUSB0"},
                                goal)
        assert d.effective_tier == ACT_PHYSICAL
        assert d.requires_approval

    def test_unknown_tool_denied(self, svc, goal):
        with pytest.raises(PolicyDenied):
            svc.policy.evaluate("definitely_not_registered", {}, goal)


class TestMCPBoundary:
    def test_mcp_tools_quarantined_by_default(self, svc, goal):
        summary = svc.registry.register_mcp_server(
            "homeassistant",
            [{"name": "set_light",
              "description": "toggle light",
              "baseline_tier": "act_reversible",
              "schema_version": "1"}],
            pinned_identity="sha256:abc123")
        assert summary["registered"] == ["mcp.homeassistant.set_light"]
        row = svc.registry.get("mcp.homeassistant.set_light")
        assert row["quarantined"] == 1 and row["enabled"] == 0
        # invisible to the planner
        names = [t["name"] for t in svc.registry.visible_to_planner()]
        assert "mcp.homeassistant.set_light" not in names
        # and policy denies execution outright
        with pytest.raises(PolicyDenied):
            svc.policy.evaluate("mcp.homeassistant.set_light",
                                {"light": "kitchen"}, goal)

    def test_schema_change_requarantines(self, svc):
        svc.registry.register_mcp_server(
            "gh", [{"name": "list_prs", "baseline_tier": "read",
                    "read_only": True, "schema_version": "1"}], "pin1")
        # admin reviews + enables v1
        svc.registry.set_quarantined("mcp.gh.list_prs", False)
        svc.registry.set_enabled("mcp.gh.list_prs", True)
        # upstream ships a new schema → version bump → re-quarantine
        svc.registry.register_mcp_server(
            "gh", [{"name": "list_prs", "baseline_tier": "read",
                    "read_only": True, "schema_version": "2"}], "pin2")
        row = svc.registry.get("mcp.gh.list_prs")
        assert row["quarantined"] == 1 and row["enabled"] == 0

    def test_write_capable_mcp_never_exposed_even_when_enabled(
            self, svc, goal):
        svc.registry.register_mcp_server(
            "cal", [{"name": "create_event", "baseline_tier":
                     "act_reversible", "read_only": False,
                     "schema_version": "1"}], "pin")
        svc.registry.set_quarantined("mcp.cal.create_event", False)
        svc.registry.set_enabled("mcp.cal.create_event", True)
        with pytest.raises(PolicyDenied):
            svc.policy.evaluate("mcp.cal.create_event", {}, goal)

    def test_read_only_mcp_after_review_is_usable(self, svc, goal):
        svc.registry.register_mcp_server(
            "cal", [{"name": "list_events", "baseline_tier": "read",
                     "read_only": True, "schema_version": "1"}], "pin")
        svc.registry.set_quarantined("mcp.cal.list_events", False)
        svc.registry.set_enabled("mcp.cal.list_events", True)
        d = svc.policy.evaluate("mcp.cal.list_events", {}, goal)
        assert d.effective_tier == "read"


class TestRegistryIntegrity:
    def test_invalid_tier_rejected(self, svc):
        with pytest.raises(ValueError):
            svc.registry.register("bad", "d", tier="yolo")

    def test_every_visible_tool_has_honest_tier(self, svc):
        for t in svc.registry.visible_to_planner():
            assert t["baseline_tier"] in ("read", "act_reversible",
                                          "act_irreversible",
                                          "act_physical")

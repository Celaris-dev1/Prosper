"""Deterministic policy enforcement point (assessment 2.4).

Risk depends on arguments, target and data sensitivity — not just the tool:

    effective_tier = max(tool.baseline_tier,
                         parameter_policy,
                         target_policy,
                         data_policy)

Unknown, disabled or quarantined tools are denied outright (MCP tools
register quarantined by default; safer failure direction).
"""
from __future__ import annotations

import fnmatch
import re
from dataclasses import dataclass

READ = "read"
ACT_REVERSIBLE = "act_reversible"
ACT_IRREVERSIBLE = "act_irreversible"
ACT_PHYSICAL = "act_physical"

TIER_ORDER = {READ: 0, ACT_REVERSIBLE: 1, ACT_IRREVERSIBLE: 2, ACT_PHYSICAL: 3}


def max_tier(a: str, b: str) -> str:
    return a if TIER_ORDER.get(a, 0) >= TIER_ORDER.get(b, 0) else b


class PolicyDenied(Exception):
    """Tool invisible/denied by policy. The loop records and replans."""


@dataclass
class PolicyDecision:
    effective_tier: str
    reasons: list
    requires_approval: bool
    exceeds_goal_cap: bool = False


# Built-in parameter policies: (tool_glob, json_path_or_key_regex, rule)
_DEFAULT_PARAM_RULES = [
    # shell-ish tools: destructive commands escalate to irreversible
    {"tools": ["shell", "run_command", "sandbox_exec"],
     "arg": "command", "pattern":
         r"(^|\s|;|&&|\|)(rm\s+-rf|sudo|mkfs|dd\s+if=|shutdown|reboot)\b",
     "elevate_to": ACT_IRREVERSIBLE,
     "reason": "destructive shell pattern"},
    {"tools": ["shell", "run_command"],
     "arg": "command",
     "pattern": r"curl|wget|nc\s|ssh\s",
     "elevate_to": ACT_IRREVERSIBLE,
     "reason": "outbound network command"},
]

# Target policies: writes outside the sandbox scratch space are real-FS
# mutations => irreversible (design section 8). Scratch roots are seeded
# from settings at construction so deployments define their own workspace.
_BASE_SCRATCH_PREFIXES = ("/tmp/", "/scratch/")


_PHYSICAL_TARGET_RE = re.compile(
    r"(serial://|/dev/(ttyUSB|ttyACM|usb)|robot|ros://)", re.I)


class PolicyEngine:
    def __init__(self, store, settings):
        self.store = store
        self.settings = settings
        self.scratch_prefixes = _BASE_SCRATCH_PREFIXES + (
            str(settings.data_dir).rstrip("/") + "/",)

    def _is_real_fs_target(self, path: str) -> bool:
        p = str(path)
        return not any(p.startswith(pref)
                       for pref in self.scratch_prefixes)

    def evaluate(self, tool_name: str, tool_args: dict,
                 goal: dict | None = None) -> PolicyDecision:
        row = self.store.one("SELECT * FROM tools WHERE name=?",
                             (tool_name,))
        if row is None:
            raise PolicyDenied(f"unknown tool {tool_name!r} "
                               "(not in registry)")
        if not row["enabled"] or row["quarantined"]:
            raise PolicyDenied(
                f"tool {tool_name!r} is "
                f"{'quarantined' if row['quarantined'] else 'disabled'}")
        if row["source"] == "mcp" and not row["read_only"]:
            raise PolicyDenied(
                f"MCP tool {tool_name!r} is write-capable; read-only MCP "
                "only until explicitly reviewed")

        tier = row["baseline_tier"]
        reasons = [f"baseline:{tier}"]

        for rule in _DEFAULT_PARAM_RULES + self._tool_param_rules(row):
            if not fnmatch.fnmatch(tool_name, rule["tools"][0]) and \
                    tool_name not in rule["tools"]:
                continue
            val = self._dig(tool_args, rule["arg"])
            if isinstance(val, str) and re.search(rule["pattern"], val):
                tier = max_tier(tier, rule["elevate_to"])
                reasons.append(f"param:{rule['reason']}")

        for key in ("path", "file", "target_path", "out_path"):
            val = self._dig(tool_args, key)
            if isinstance(val, str) and val and \
                    self._is_real_fs_target(val):
                tier = max_tier(tier, ACT_IRREVERSIBLE)
                reasons.append("target:real-filesystem-write")
                break

        joined = str(tool_args).lower()
        if _PHYSICAL_TARGET_RE.search(joined):
            tier = ACT_PHYSICAL
            reasons.append("target:physical-device")

        exceeds_goal_cap = False
        if isinstance(goal, dict):
            gmax = goal.get("permission_tier") or READ
            # goal.permission_tier is the cap for this goal; exceeding it is
            # surfaced to the loop (escalation), never silently cut.
            exceeds_goal_cap = TIER_ORDER[tier] > TIER_ORDER[gmax]

        requires_approval = tier in (ACT_IRREVERSIBLE, ACT_PHYSICAL)
        return PolicyDecision(tier, reasons, requires_approval)

    @staticmethod
    def _dig(args: dict, dotted: str):
        cur = args
        for part in dotted.split("."):
            if not isinstance(cur, dict):
                return None
            cur = cur.get(part)
        return cur

    @staticmethod
    def _tool_param_rules(tool_row) -> list:
        import json
        try:
            rules = json.loads(tool_row["param_policy_json"] or "[]")
            for r in rules:
                r.setdefault("tools", [tool_row["name"]])
            return rules
        except (ValueError, TypeError):
            return []

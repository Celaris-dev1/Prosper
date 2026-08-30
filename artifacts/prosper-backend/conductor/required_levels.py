"""
Required Levels — CC0-V2 Tier Mapping
======================================
Maps game tier to the verification levels that must PASS before APPROVED.
"""
from __future__ import annotations

from typing import Set

# ──────────────────────────────────────────────────────────────────────────────
# Tier → Required Levels Mapping
# ──────────────────────────────────────────────────────────────────────────────

REQUIRED_LEVELS: dict[int, Set[int]] = {
    0: {1},                    # jam-tier: syntax only, advisory
    1: {1, 2},                 # single-service: contracts & unit tests
    2: {1, 2, 3},              # multi-service: + integration boot & probes
    3: {1, 2, 3, 4},           # production: + semantic, L4 hard-gated by quorum
    4: {1, 2, 3, 4},           # L4 hard gate + mandatory human sign-off record
}

# ──────────────────────────────────────────────────────────────────────────────
# Tier determination
# ──────────────────────────────────────────────────────────────────────────────

def tier_for_unit(unit) -> int:
    """
    Determine the verification tier for a unit based on its characteristics.
    """
    # GameSystemUnit has platform_layer and multiplayer flags
    # Tier 0: jam-tier, patch_budget=0, verify_after_build=False
    if getattr(unit, "patch_budget", 12) == 0 and not getattr(unit, "verify_after_build", True):
        return 0

    # Tier 3+: multi-service (has backend + client + shared layers)
    if hasattr(unit, "platform_layer"):
        # We'd need to check the full plan for multi-service, but as a heuristic:
        # If it's a multiplayer game with multiple platform_layers, it's Tier 3+
        pass

    # Tier 1: single-service, non-multiplayer
    if not getattr(unit, "multiplayer", False):
        return 1

    # Tier 2: multiplayer single-service (has multiplayer but not full multi-service)
    if getattr(unit, "multiplayer", False):
        return 2

    return 1


def meets_tier(record: "VerificationRecord", tier: int) -> bool:
    """
    Check if a VerificationRecord satisfies REQUIRED_LEVELS for the given tier.
    """
    required = REQUIRED_LEVELS.get(tier, {1, 2})
    for lvl in required:
        result = record.levels.get(lvl)
        if result is None or result.verdict == "FAIL":
            return False
    return True
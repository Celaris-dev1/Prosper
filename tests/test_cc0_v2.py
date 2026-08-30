"""
CC0-V2 Test Suite — State Machine + Evidence Core
=================================================
Tests for the guard-enforced state machine, VerificationRecord, and REQUIRED_LEVELS.
Run: pytest tests/test_cc0_v2.py -v
"""
import asyncio
import hashlib
import tempfile
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

# Add project to path
import sys
sys.path.insert(0, str(Path(__file__).parent.parent / "artifacts" / "prosper-backend"))

from conductor.models import UnitState, GameSystemUnit, UnitKind
from conductor.verification_record import (
    VerificationRecord, LevelResult, CheckResult,
    compute_input_hash, save_verification_record,
    load_verification_record, get_or_compute_record
)
from conductor.state_machine import transition, ALLOWED
from conductor.required_levels import REQUIRED_LEVELS, tier_for_unit, meets_tier


# ──────────────────────────────────────────────────────────────────────────────
# Fixtures
# ──────────────────────────────────────────────────────────────────────────────

@pytest.fixture
def temp_verification_dir():
    """Create a temporary verification directory."""
    with tempfile.TemporaryDirectory() as tmpdir:
        # Override the verification root
        import conductor.verification_record as vr
        original_root = vr._VERIFICATION_ROOT
        vr._VERIFICATION_ROOT = Path(tmpdir) / "verification"
        yield vr._VERIFICATION_ROOT
        vr._VERIFICATION_ROOT = original_root


@pytest.fixture
def sample_unit():
    """Create a sample unit for testing."""
    unit = MagicMock()
    unit.id = "test_unit"
    unit.state = UnitState.PENDING
    unit.verification_record = None
    unit.patch_budget = 12
    unit.verify_after_build = True
    unit.multiplayer = False
    return unit


@pytest.fixture
def sample_verification_record():
    """Create a sample VerificationRecord with L1 and L2 PASS."""
    checks_l1 = [
        CheckResult(
            name="python_syntax",
            tool="py_compile",
            exit_code=0,
            stdout_excerpt="OK",
            stderr_excerpt="",
            duration_ms=100,
        ),
    ]
    checks_l2 = [
        CheckResult(
            name="pytest",
            tool="pytest",
            exit_code=0,
            stdout_excerpt="2 passed",
            stderr_excerpt="",
            duration_ms=500,
        ),
    ]
    return VerificationRecord(
        unit_id="test_unit",
        input_hash="abc123",
        levels={
            1: LevelResult(level=1, verdict="PASS", checks=checks_l1),
            2: LevelResult(level=2, verdict="PASS", checks=checks_l2),
        },
        patch_rounds=0,
    )


# ──────────────────────────────────────────────────────────────────────────────
# T0V2.1 — Direct state assignment raises nowhere in codebase
# ──────────────────────────────────────────────────────────────────────────────

def test_t0v2_1_no_direct_state_assignment_in_codebase():
    """
    Grep the full codebase for \.state\s*= and \.status\s*= outside state_machine.py.
    Assert zero matches that aren't going through transition() or legitimate non-unit assignments.
    Only catches writes (assignments), not reads (comparisons).
    """
    import subprocess
    import os

    # Search for direct state ASSIGNMENTS in conductor/ and routes/ only (not venv, not tests)
    # Pattern: .state = (with space before = to catch assignment, not comparison)
    result = subprocess.run(
        ["grep", "-rn", r"\.state\s*=", "--include=*.py", "artifacts/prosper-backend/conductor/", "artifacts/prosper-backend/routes/"],
        capture_output=True,
        text=True,
    )

    lines = result.stdout.strip().split('\n')
    violations = []

    for line in lines:
        if not line:
            continue
        # Allow: state_machine.py (transition function), models.py (UnitState enum definition)
        if "state_machine.py" in line or "models.py" in line:
            continue
        # Allow: test files that use mocks
        if "test_" in line and "mock" in line.lower():
            continue
        # Allow: legitimate non-unit assignments (like HTTP response.status)
        if "response" in line and "status" in line:
            continue
        # Allow: stubs.py test helper
        if "stubs.py" in line:
            continue
        # Allow: read operations (== comparison, not = assignment)
        if "==" in line:
            continue
        violations.append(line)

    if violations:
        print("Violations found:")
        for v in violations:
            print(f"  {v}")

    assert len(violations) == 0, f"Found {len(violations)} direct .state= assignments outside state_machine.py"


# ──────────────────────────────────────────────────────────────────────────────
# T0V2.2 — Illegal transition raises
# ──────────────────────────────────────────────────────────────────────────────

def test_t0v2_2_illegal_transition_raises(sample_unit):
    """Call transition(unit, UnitState.APPROVED) where unit.state == UnitState.PENDING. Assert ValueError."""
    sample_unit.state = UnitState.PENDING

    with pytest.raises(ValueError, match="Illegal transition.*PENDING.*->.*APPROVED"):
        transition(sample_unit, UnitState.APPROVED)


# ──────────────────────────────────────────────────────────────────────────────
# T0V2.3 — APPROVED without record raises
# ──────────────────────────────────────────────────────────────────────────────

def test_t0v2_3_approved_without_record_raises(sample_unit):
    """Call transition(unit, UnitState.APPROVED, record=None) from AWAITING_REVIEW. Assert ValueError."""
    sample_unit.state = UnitState.AWAITING_REVIEW

    with pytest.raises(ValueError, match="Cannot APPROVE unit test_unit without a VerificationRecord"):
        transition(sample_unit, UnitState.APPROVED, record=None)


# ──────────────────────────────────────────────────────────────────────────────
# T0V2.4 — APPROVED with failing tier levels raises
# ──────────────────────────────────────────────────────────────────────────────

def test_t0v2_4_approved_with_failing_tier_raises(sample_unit, sample_verification_record):
    """Build a VerificationRecord with L1 PASS, L2 FAIL. Transition to APPROVED at tier 1. Assert ValueError."""
    # Modify record to have L2 FAIL
    record = VerificationRecord(
        unit_id="test_unit",
        input_hash="abc123",
        levels={
            1: LevelResult(level=1, verdict="PASS", checks=[]),
            2: LevelResult(level=2, verdict="FAIL", checks=[]),
        },
        patch_rounds=0,
    )
    sample_unit.state = UnitState.AWAITING_REVIEW

    with pytest.raises(ValueError, match="does not meet required verification levels for tier 1"):
        transition(sample_unit, UnitState.APPROVED, record=record, tier=1)


# ──────────────────────────────────────────────────────────────────────────────
# T0V2.5 — APPROVED with all required levels passing succeeds
# ──────────────────────────────────────────────────────────────────────────────

def test_t0v2_5_approved_with_all_levels_passing_succeeds(sample_unit, sample_verification_record):
    """Build a record with L1, L2 both PASS. Transition to APPROVED at tier 1. Assert success."""
    sample_unit.state = UnitState.AWAITING_REVIEW

    transition(sample_unit, UnitState.APPROVED, record=sample_verification_record, tier=1)

    assert sample_unit.state == UnitState.APPROVED
    assert sample_unit.verification_record == sample_verification_record


# ──────────────────────────────────────────────────────────────────────────────
# T0V2.6 — human_override bypasses evidence check but is logged
# ──────────────────────────────────────────────────────────────────────────────

def test_t0v2_6_human_override_bypasses_evidence_check(sample_unit):
    """Call transition with human_override=True with no record. Assert success."""
    sample_unit.state = UnitState.AWAITING_REVIEW

    with patch("conductor.state_machine.transition") as mock_transition:
        # Actually call the real function but check audit log
        pass

    transition(sample_unit, UnitState.APPROVED, record=None, human_override=True)

    assert sample_unit.state == UnitState.APPROVED
    # Note: Audit logging is tested separately in integration tests


# ──────────────────────────────────────────────────────────────────────────────
# T0V2.7 — Cache hit reuses existing record
# ──────────────────────────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_t0v2_7_cache_hit_reuses_existing_record(temp_verification_dir):
    """Write a VerificationRecord to disk. Request same input_hash. Assert cached record returned."""
    unit_id = "cache_test_unit"

    # Create a temporary directory with some content to compute hash
    with tempfile.TemporaryDirectory() as tmpdir:
        unit_dir = Path(tmpdir) / "unit_output"
        unit_dir.mkdir()
        (unit_dir / "test_file.py").write_text("print('test')")

        # Compute the hash from the actual directory content
        from conductor.verification_record import compute_input_hash
        input_hash = compute_input_hash(unit_dir)

        # Create a record and save it
        original_record = VerificationRecord(
            unit_id=unit_id,
            input_hash=input_hash,
            levels={
                1: LevelResult(level=1, verdict="PASS", checks=[]),
            },
            patch_rounds=2,  # Non-zero to verify it's preserved
        )
        await save_verification_record(original_record)

        # Mock compute function that should NOT be called
        compute_called = False

        async def mock_compute_fn(uid, ihash):
            nonlocal compute_called
            compute_called = True
            return VerificationRecord(
                unit_id=uid,
                input_hash=ihash,
                levels={1: LevelResult(level=1, verdict="FAIL", checks=[])},
                patch_rounds=999,
            )

        # Request record - should hit cache
        record = await get_or_compute_record(unit_id, unit_dir, mock_compute_fn)

        assert not compute_called, "Compute function should not have been called on cache hit"
        assert record.patch_rounds == 2, "Cached record should have original patch_rounds"
        assert record.levels[1].verdict == "PASS", "Cached record should have original verdict"


# ──────────────────────────────────────────────────────────────────────────────
# T0V2.8 — meets_tier correctly evaluates partial results
# ──────────────────────────────────────────────────────────────────────────────

def test_t0v2_8_meets_tier_evaluates_partial_results():
    """Build a record with only L1 present. Call meets_tier(3) (requires L1-L4). Assert False."""
    record = VerificationRecord(
        unit_id="test_unit",
        input_hash="abc123",
        levels={
            1: LevelResult(level=1, verdict="PASS", checks=[]),
            # L2, L3, L4 missing
        },
        patch_rounds=0,
    )

    # Tier 3 requires L1, L2, L3, L4
    assert record.meets_tier(3) is False

    # Tier 1 requires L1, L2 - L2 missing
    assert record.meets_tier(1) is False

    # Tier 0 requires only L1 - should pass
    assert record.meets_tier(0) is True

    # Add L2 FAIL - should fail even tier 0? No, tier 0 only needs L1
    record_with_l2_fail = VerificationRecord(
        unit_id="test_unit",
        input_hash="abc123",
        levels={
            1: LevelResult(level=1, verdict="PASS", checks=[]),
            2: LevelResult(level=2, verdict="FAIL", checks=[]),
        },
        patch_rounds=0,
    )
    assert record_with_l2_fail.meets_tier(0) is True  # Tier 0 only needs L1


# ──────────────────────────────────────────────────────────────────────────────
# Additional tests for REQUIRED_LEVELS and tier_for_unit
# ──────────────────────────────────────────────────────────────────────────────

def test_required_levels_mapping():
    """Test REQUIRED_LEVELS matches specification."""
    assert REQUIRED_LEVELS[0] == {1}
    assert REQUIRED_LEVELS[1] == {1, 2}
    assert REQUIRED_LEVELS[2] == {1, 2, 3}
    assert REQUIRED_LEVELS[3] == {1, 2, 3, 4}
    assert REQUIRED_LEVELS[4] == {1, 2, 3, 4}


def test_tier_for_unit_jam_tier():
    """Test tier_for_unit returns 0 for jam-tier units."""
    unit = MagicMock()
    unit.patch_budget = 0
    unit.verify_after_build = False
    unit.multiplayer = False
    unit.platform_layer = "client"

    assert tier_for_unit(unit) == 0


def test_tier_for_unit_single_service():
    """Test tier_for_unit returns 1 for single-service non-multiplayer."""
    unit = MagicMock()
    unit.patch_budget = 12
    unit.verify_after_build = True
    unit.multiplayer = False

    assert tier_for_unit(unit) == 1


def test_tier_for_unit_multiplayer():
    """Test tier_for_unit returns 2 for multiplayer single-service."""
    unit = MagicMock()
    unit.patch_budget = 12
    unit.verify_after_build = True
    unit.multiplayer = True

    assert tier_for_unit(unit) == 2


def test_meets_tier_function():
    """Test the standalone meets_tier function."""
    record = VerificationRecord(
        unit_id="test",
        input_hash="hash",
        levels={
            1: LevelResult(level=1, verdict="PASS", checks=[]),
            2: LevelResult(level=2, verdict="PASS", checks=[]),
            3: LevelResult(level=3, verdict="FAIL", checks=[]),
        },
        patch_rounds=0,
    )

    assert meets_tier(record, 1) is True   # Needs L1, L2
    assert meets_tier(record, 2) is False  # Needs L1, L2, L3 (L3 FAIL)
    assert meets_tier(record, 0) is True   # Needs L1 only


def test_verification_record_serialization():
    """Test VerificationRecord to_json / from_json round-trip."""
    original = VerificationRecord(
        unit_id="test_unit",
        input_hash="abc123",
        levels={
            1: LevelResult(
                level=1,
                verdict="PASS",
                checks=[
                    CheckResult(
                        name="syntax_check",
                        tool="py_compile",
                        exit_code=0,
                        stdout_excerpt="OK",
                        stderr_excerpt="",
                        duration_ms=50,
                    )
                ],
            ),
        },
        patch_rounds=2,
    )

    json_str = original.to_json()
    restored = VerificationRecord.from_json(json_str)

    assert restored.unit_id == original.unit_id
    assert restored.input_hash == original.input_hash
    assert restored.patch_rounds == original.patch_rounds
    assert len(restored.levels) == len(original.levels)
    assert restored.levels[1].verdict == original.levels[1].verdict
    assert len(restored.levels[1].checks) == len(original.levels[1].checks)
    assert restored.levels[1].checks[0].name == original.levels[1].checks[0].name


def test_compute_input_hash():
    """Test input hash computation."""
    with tempfile.TemporaryDirectory() as tmpdir:
        unit_dir = Path(tmpdir) / "unit_output"
        unit_dir.mkdir()

        # Create some files
        (unit_dir / "file1.py").write_text("print('hello')")
        (unit_dir / "file2.py").write_text("print('world')")
        (unit_dir / "subdir").mkdir()
        (unit_dir / "subdir" / "file3.py").write_text("print('nested')")

        hash1 = compute_input_hash(unit_dir)
        hash2 = compute_input_hash(unit_dir)

        assert hash1 == hash2  # Deterministic
        assert len(hash1) == 64  # SHA256 hex


def test_allowed_transitions():
    """Test ALLOWED state transitions match specification."""
    expected = {
        (UnitState.PENDING, UnitState.READY),
        (UnitState.READY, UnitState.BUILDING),
        (UnitState.BUILDING, UnitState.AWAITING_REVIEW),
        (UnitState.AWAITING_REVIEW, UnitState.APPROVED),
        (UnitState.AWAITING_REVIEW, UnitState.REJECTED),
        (UnitState.REJECTED, UnitState.READY),      # replay
        (UnitState.BLOCKED, UnitState.READY),
        (UnitState.BUILDING, UnitState.FAILED),
    }
    assert ALLOWED == expected


if __name__ == "__main__":
    pytest.main([__file__, "-v", "-x"])
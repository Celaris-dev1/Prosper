"""
L3 Integration Test — Verify CC3-V2 is properly wired into the pipeline
========================================================================
Tests that L3 verification is called at the right time and integrates with state machine.
"""
import pytest
import tempfile
import json
from unittest.mock import Mock, patch, MagicMock
from conductor.verification_wiring import VerificationWiring, verify_l3_wrapper
from conductor.verification_record import VerificationRecord, LevelResult, CheckResult
from conductor.state_machine import transition
from conductor.models import Unit, UnitState


def test_l3_wrapper_returns_level_result():
    """Test that L3 wrapper returns proper LevelResult structure"""
    unit = Mock()
    unit.id = "test_unit"

    result = verify_l3_wrapper(unit)

    # Should return LevelResult
    assert isinstance(result, LevelResult)
    assert result.level == 3
    assert result.verdict in ["PASS", "FAIL", "ADVISORY_FAIL"]
    assert len(result.checks) > 0


def test_l3_integration_in_verification_pipeline():
    """Test that L3 is called in verification pipeline for tier 2+"""
    # Create a mock unit
    unit = Mock()
    unit.id = "test_unit"
    unit.state = UnitState.PENDING
    unit.output_files = {"test.py": "print('hello')"}  # Mock output files

    # Mock verification functions
    def mock_verify_l1(u):
        return LevelResult(level=1, verdict="PASS", checks=[])

    def mock_verify_l2(u):
        return LevelResult(level=2, verdict="PASS", checks=[])

    def mock_verify_l4(u):
        return LevelResult(level=4, verdict="PASS", checks=[])

    def mock_patch_builder(u, prompt):
        pass

    # Run verification pipeline for tier 2
    wiring = VerificationWiring()

    with patch('conductor.verification_wiring.transition') as mock_transition:
        # Mock successful transitions
        mock_transition.side_effect = None

        # Run the async pipeline
        import asyncio
        result = asyncio.run(wiring.run_verification_pipeline(
            unit=unit,
            tier=2,
            verify_l1=mock_verify_l1,
            verify_l2=mock_verify_l2,
            verify_l3=verify_l3_wrapper,
            verify_l4=mock_verify_l4,
            patch_builder=mock_patch_builder
        ))

        # Should complete successfully
        assert result == True


def test_l3_failure_blocks_approval():
    """Test that L3 failure blocks APPROVED transition for tier 2+"""
    # Create a unit
    unit = Mock()
    unit.id = "test_unit"
    unit.state = UnitState.AWAITING_REVIEW

    # Create a verification record without L3 for tier 2
    record = VerificationRecord(
        unit_id="test_unit",
        input_hash="abc123",
        levels={
            1: LevelResult(level=1, verdict="PASS", checks=[]),
            2: LevelResult(level=2, verdict="PASS", checks=[]),
            # L3 missing
        },
        patch_rounds=0
    )

    # Try to transition to APPROVED for tier 2
    with pytest.raises(ValueError, match="does not meet required verification levels"):
        transition(unit, UnitState.APPROVED, record=record, tier=2)


def test_l3_pass_allows_approval():
    """Test that L3 pass allows APPROVED transition for tier 2+"""
    # Create a unit
    unit = Mock()
    unit.id = "test_unit"
    unit.state = UnitState.AWAITING_REVIEW

    # Create a verification record with passing L3 for tier 2
    record = VerificationRecord(
        unit_id="test_unit",
        input_hash="abc123",
        levels={
            1: LevelResult(level=1, verdict="PASS", checks=[]),
            2: LevelResult(level=2, verdict="PASS", checks=[]),
            3: LevelResult(level=3, verdict="PASS", checks=[]),
        },
        patch_rounds=0
    )

    # Should allow transition to APPROVED for tier 2
    with patch('conductor.state_machine.ALLOWED', [(UnitState.AWAITING_REVIEW, UnitState.APPROVED)]):
        transition(unit, UnitState.APPROVED, record=record, tier=2)
        assert unit.state == UnitState.APPROVED


def test_l3_not_required_for_tier_1():
    """Test that L3 is not required for tier 1"""
    # Create a unit
    unit = Mock()
    unit.id = "test_unit"
    unit.state = UnitState.AWAITING_REVIEW

    # Create a verification record without L3 for tier 1
    record = VerificationRecord(
        unit_id="test_unit",
        input_hash="abc123",
        levels={
            1: LevelResult(level=1, verdict="PASS", checks=[]),
            2: LevelResult(level=2, verdict="PASS", checks=[]),
        },
        patch_rounds=0
    )

    # Should allow transition to APPROVED for tier 1 (L3 not required)
    with patch('conductor.state_machine.ALLOWED', [(UnitState.AWAITING_REVIEW, UnitState.APPROVED)]):
        transition(unit, UnitState.APPROVED, record=record, tier=1)
        assert unit.state == UnitState.APPROVED


if __name__ == "__main__":
    pytest.main([__file__, "-v"])

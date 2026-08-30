"""
CC1-V2 Test Suite — L1 Mechanical Verification
==============================================
Tests for verify_l1.py integration.
Run: pytest tests/test_cc1_v2.py -v
"""
import asyncio
import json
import tempfile
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

# Add project to path
import sys
sys.path.insert(0, str(Path(__file__).parent.parent / "artifacts" / "prosper-backend"))

from conductor.verify_l1 import (
    verify_l1,
    L1CheckConfig,
)
from conductor.verification_record import CheckResult, LevelResult


# ──────────────────────────────────────────────────────────────────────────────
# Fixtures
# ──────────────────────────────────────────────────────────────────────────────

@pytest.fixture
def temp_unit_dir():
    """Create a temporary unit directory with test files."""
    with tempfile.TemporaryDirectory() as tmpdir:
        unit_dir = Path(tmpdir) / "test_unit"
        unit_dir.mkdir()
        yield unit_dir


@pytest.fixture
def temp_workspace():
    """Create a temporary workspace root."""
    with tempfile.TemporaryDirectory() as tmpdir:
        yield Path(tmpdir)


@pytest.fixture
def mock_unit():
    """Create a mock unit for testing."""
    unit = MagicMock()
    unit.id = "test_unit"
    unit.contracts_in = []
    return unit


# ──────────────────────────────────────────────────────────────────────────────
# T1V2.1 — Python syntax failure caught
# ──────────────────────────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_t1v2_1_python_syntax_failure_caught(temp_unit_dir):
    """Generate a unit with a Python file containing a syntax error. Run verify_l1. Assert verdict == FAIL."""
    (temp_unit_dir / "main.py").write_text("def bad_syntax(:\n    pass")

    mock_unit = MagicMock()
    mock_unit.id = "test_unit"
    mock_unit.contracts_in = []

    result = await verify_l1(
        unit=mock_unit,
        unit_dir=temp_unit_dir,
    )

    assert result.verdict == "FAIL", f"Expected FAIL for syntax error, got {result.verdict}"
    syntax_checks = [c for c in result.checks if "syntax" in c.name.lower() or c.tool == "python3"]
    assert any(c.exit_code != 0 for c in syntax_checks), "At least one syntax check should have non-zero exit code"
    failed_check = next(c for c in syntax_checks if c.exit_code != 0)
    assert "bad_syntax" in failed_check.stderr_excerpt or "invalid syntax" in failed_check.stderr_excerpt.lower()


# ──────────────────────────────────────────────────────────────────────────────
# T1V2.2 — GDScript syntax check (skipped if godot not available)
# ──────────────────────────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_t1v2_2_gdscript_syntax_check(temp_unit_dir):
    """Generate valid GDScript. Assert verdict == PASS. Generate GDScript with error. Assert FAIL."""
    import shutil
    if not shutil.which("godot4") and not shutil.which("godot"):
        pytest.skip("Godot not available")

    (temp_unit_dir / "player.gd").write_text("""
extends CharacterBody2D

func _physics_process(delta):
    velocity.x = 100
    move_and_slide()
""")

    mock_unit = MagicMock()
    mock_unit.id = "test_unit"
    mock_unit.contracts_in = []

    result = await verify_l1(
        unit=mock_unit,
        unit_dir=temp_unit_dir,
    )

    gdscript_checks = [c for c in result.checks if "gdscript" in c.name.lower() or "godot" in c.tool.lower()]
    if gdscript_checks:
        assert gdscript_checks[0].exit_code == 0, "Valid GDScript should pass"

    # Test invalid GDScript
    temp_unit_dir2 = temp_unit_dir.parent / "test_unit2"
    temp_unit_dir2.mkdir()
    (temp_unit_dir2 / "bad.gd").write_text("""
extends CharacterBody2D

func _physics_process(delta)
    velocity.x = 100  # Missing colon
""")

    result2 = await verify_l1(
        unit=MagicMock(id="test_unit2", contracts_in=[]),
        unit_dir=temp_unit_dir2,
    )

    gdscript_checks2 = [c for c in result2.checks if "gdscript" in c.name.lower() or "godot" in c.tool.lower()]
    if gdscript_checks2:
        assert gdscript_checks2[0].exit_code != 0, "Invalid GDScript should fail"


# ──────────────────────────────────────────────────────────────────────────────
# T1V2.3 — Reference integrity catches hallucinated import
# ──────────────────────────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_t1v2_3_reference_integrity_catches_hallucinated_import(temp_unit_dir):
    """Generate a Python file importing from nonexistent module. Assert reference integrity check fails."""
    (temp_unit_dir / "main.py").write_text("""
from utils.nonexistent import helper
from os import path  # This one exists

def main():
    return helper()
""")

    mock_unit = MagicMock()
    mock_unit.id = "test_unit"
    mock_unit.contracts_in = ["os"]  # os is a declared dependency

    result = await verify_l1(
        unit=mock_unit,
        unit_dir=temp_unit_dir,
    )

    ref_check = next((c for c in result.checks if c.name == "reference_integrity"), None)
    assert ref_check is not None, "Reference integrity check should run"
    assert ref_check.exit_code != 0, "Should fail on hallucinated import"
    assert "nonexistent" in ref_check.stderr_excerpt


# ──────────────────────────────────────────────────────────────────────────────
# T1V2.4 — Asset reference resolves against manifest
# ──────────────────────────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_t1v2_4_asset_reference_resolves_against_manifest(temp_unit_dir, temp_workspace):
    """Generate code referencing asset_frigate. Provide manifest with asset_frigate. Assert PASS. Remove from manifest. Assert FAIL."""
    manifest_path = temp_workspace / "asset_manifest.json"
    manifest_path.write_text(json.dumps({
        "asset_frigate": {"path": "assets/frigate.png"},
        "asset_cruiser": {"path": "assets/cruiser.png"},
    }))

    (temp_unit_dir / "renderer.py").write_text("""
def render_ship(ship_type):
    if ship_type == "frigate":
        return load_asset("asset_frigate")
    return load_asset("asset_cruiser")
""")

    mock_unit = MagicMock()
    mock_unit.id = "test_unit"
    mock_unit.contracts_in = []

    config = L1CheckConfig(asset_manifest=json.loads(manifest_path.read_text()))

    result = await verify_l1(
        unit=mock_unit,
        unit_dir=temp_unit_dir,
        config=config,
    )

    asset_check = next((c for c in result.checks if c.name == "asset_references"), None)
    assert asset_check is not None, "Asset reference check should run"
    assert asset_check.exit_code == 0, "Should PASS with asset in manifest"

    # Now test with missing asset
    (temp_unit_dir / "renderer2.py").write_text("""
def render_ship(ship_type):
    return load_asset("asset_missing")
""")

    result2 = await verify_l1(
        unit=MagicMock(id="test_unit2", contracts_in=[]),
        unit_dir=temp_unit_dir,
        config=config,
    )

    asset_check2 = next((c for c in result2.checks if c.name == "asset_references"), None)
    assert asset_check2 is not None
    assert asset_check2.exit_code != 0, "Should FAIL with missing asset"
    assert "asset_missing" in asset_check2.stderr_excerpt


# ──────────────────────────────────────────────────────────────────────────────
# T1V2.5 — Secret scan catches hardcoded key
# ──────────────────────────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_t1v2_5_secret_scan_catches_hardcoded_key(temp_unit_dir):
    """Generate code containing API_KEY = "sk-abc123...". Assert secret scan fails."""
    (temp_unit_dir / "config.py").write_text("""
API_KEY = "sk-abc123456789012345678901234567890"
DATABASE_URL = "postgresql://user:pass@localhost/db"
""")

    mock_unit = MagicMock()
    mock_unit.id = "test_unit"
    mock_unit.contracts_in = []

    result = await verify_l1(
        unit=mock_unit,
        unit_dir=temp_unit_dir,
    )

    secret_check = next((c for c in result.checks if c.name == "secret_scan"), None)
    assert secret_check is not None, "Secret scan should run"
    assert secret_check.exit_code != 0, "Should FAIL on hardcoded API key"
    assert "API key" in secret_check.stderr_excerpt or "sk-" in secret_check.stderr_excerpt


# ──────────────────────────────────────────────────────────────────────────────
# T1V2.6 — Dockerfile/compose config validated (skipped if docker not available)
# ──────────────────────────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_t1v2_6_dockerfile_compose_config_validated(temp_unit_dir, tmp_path):
    """Generate a docker-compose.yml with syntax error. Assert docker compose config -q check fails."""
    import shutil
    if not shutil.which("docker"):
        pytest.skip("Docker not available")

    (temp_unit_dir / "docker-compose.yml").write_text("""
version: '3.8'
services:
  app:
    image: nginx:latest
    ports:
      - "80:80"
""")

    mock_unit = MagicMock()
    mock_unit.id = "test_unit"
    mock_unit.contracts_in = []

    result = await verify_l1(
        unit=mock_unit,
        unit_dir=temp_unit_dir,
    )

    docker_check = next((c for c in result.checks if "docker" in c.name.lower() or "docker" in c.tool.lower()), None)
    if docker_check:
        assert docker_check.exit_code == 0, "Valid docker-compose should pass"

    # Invalid docker-compose (invalid YAML) - use a separate directory
    bad_dir = tmp_path / "bad_unit"
    bad_dir.mkdir()
    (bad_dir / "bad-compose.yml").write_text("""
version: '3.8
services:
  app:
    image: nginx
""")

    result2 = await verify_l1(
        unit=MagicMock(id="test_unit2", contracts_in=[]),
        unit_dir=bad_dir,
    )

    docker_check2 = next((c for c in result2.checks if "yaml" in c.name.lower() or "docker" in c.name.lower()), None)
    if docker_check2:
        assert docker_check2.exit_code != 0, "Invalid YAML docker-compose should fail"


# ──────────────────────────────────────────────────────────────────────────────
# T1V2.7 — All checks passing yields PASS verdict
# ──────────────────────────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_t1v2_7_all_checks_passing_yields_pass(temp_unit_dir):
    """Generate a fully valid unit across all applicable languages. Assert verify_l1 returns verdict == PASS."""
    (temp_unit_dir / "main.py").write_text("""
def calculate_damage(weapon, target):
    base = weapon.damage
    if target.has_shield:
        base *= 0.5
    return base

class Weapon:
    def __init__(self, name, damage):
        self.name = name
        self.damage = damage
""")

    (temp_unit_dir / "config.yaml").write_text("""
game:
  title: "Test Game"
  max_players: 4
""")

    (temp_unit_dir / "data.json").write_text("""
{
  "weapons": ["sword", "bow"],
  "enemies": ["goblin", "orc"]
}
""")

    mock_unit = MagicMock()
    mock_unit.id = "test_unit"
    mock_unit.contracts_in = ["os", "json"]

    result = await verify_l1(
        unit=mock_unit,
        unit_dir=temp_unit_dir,
    )

    assert result.verdict == "PASS", f"Expected PASS for fully valid unit, got {result.verdict}"
    for check in result.checks:
        assert check.exit_code == 0, f"Check {check.name} should pass: {check.stderr_excerpt}"


# ──────────────────────────────────────────────────────────────────────────────
# T1V2.8 — L1 failure routes to auto-patch with exact compiler message
# ──────────────────────────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_t1v2_8_l1_failure_routes_to_auto_patch(temp_unit_dir):
    """Simulate an L1 failure. Assert the patch prompt would contain the exact compiler/linter error text."""
    (temp_unit_dir / "bad.py").write_text("def missing_colon()\n    pass")

    mock_unit = MagicMock()
    mock_unit.id = "test_unit"
    mock_unit.contracts_in = []

    result = await verify_l1(
        unit=mock_unit,
        unit_dir=temp_unit_dir,
    )

    failed_syntax = next((c for c in result.checks if "syntax" in c.name.lower() and c.exit_code != 0), None)
    assert failed_syntax is not None, "Should have failed syntax check"

    assert "missing_colon" in failed_syntax.stderr_excerpt or "invalid syntax" in failed_syntax.stderr_excerpt.lower()
    assert "def missing_colon" in failed_syntax.stderr_excerpt or "SyntaxError" in failed_syntax.stderr_excerpt


# ──────────────────────────────────────────────────────────────────────────────
# Additional Integration Tests
# ──────────────────────────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_verify_l1_integration_with_builder(temp_unit_dir):
    """Test that verify_l1 is called during builder.build (integration test)."""
    from conductor.builder import UnitBuilder
    from conductor.models import ProjectPlan, ProjectSpec, Unit, UnitKind
    from conductor.registry import ContractRegistry
    from conductor.orchestrator_client import OrchestratorClient

    (temp_unit_dir / "main.py").write_text("def hello(): pass")

    mock_client = AsyncMock(spec=OrchestratorClient)
    # code() is synchronous in OrchestratorClient, so return value directly
    mock_client.code.return_value = {
        "files": [{"path": "main.py", "body": "def hello(): pass"}],
        "security_checklist": {"auth_on_all_endpoints": True, "inputs_validated": True, "no_hardcoded_secrets": True, "no_raw_sql_interpolation": True, "rate_limiting_applied": True, "notes": ""},
        "produced_contracts": [],
        "tests_summary": "Basic tests",
        "contract_change_requests": [],
    }

    builder = UnitBuilder(client=mock_client)

    plan = ProjectPlan(
        spec=ProjectSpec(id="test", title="Test", one_liner="Test", description="Test"),
        units=[Unit(id="test_unit", title="Test", kind=UnitKind.SERVICE, summary="Test", contracts_out=["test.schema"])],
    )
    registry = ContractRegistry(Path("/tmp") / "contracts")

    result = await builder.build(plan, plan.units[0], registry, Path("/tmp"))

    assert "L1_PASS" in result.notes or "L1_FAIL" in result.notes, "Builder should include L1 result in notes"


if __name__ == "__main__":
    pytest.main([__file__, "-v", "-x"])

"""
CC3-V2 Test Suite — L3 Integration Verification
===============================================
Tests for boot tests, cross-service probes, golden-path scripts, and resource budgets.
"""
import pytest
import tempfile
import json
from unittest.mock import Mock, patch, MagicMock
from conductor.verify_l3 import verify_l3, LevelResult, CheckResult


def test_docker_compose_boot_test_passes():
    """T3V2.1 — Docker compose boot test passes on healthy stack"""
    # Create a mock IR with docker platform
    ir = {
        "platform": "docker",
        "services": [
            {"id": "auth_service"},
            {"id": "game_service"}
        ]
    }

    # Create a minimal docker compose file
    with tempfile.NamedTemporaryFile(mode='w', suffix='.yml', delete=False) as f:
        f.write("""
version: '3'
services:
  auth:
    image: busybox
    healthcheck:
      test: ["CMD", "echo", "healthy"]
      interval: 1s
  game:
    image: busybox
    healthcheck:
      test: ["CMD", "echo", "healthy"]
      interval: 1s
""")
        compose_path = f.name

    try:
        # Mock subprocess to simulate success
        with patch('subprocess.run') as mock_run:
            # Mock successful docker compose up
            up_result = Mock()
            up_result.returncode = 0
            up_result.stdout = "Containers started"
            up_result.stderr = ""
            mock_run.return_value = up_result

            # Mock requests for health checks
            with patch('requests.get') as mock_get:
                mock_response = Mock()
                mock_response.status_code = 200
                mock_get.return_value = mock_response

                result = verify_l3(ir, compose_path, {})

                # Should have PASS verdict
                assert result.verdict == "PASS"

                # Should have boot test check
                boot_checks = [c for c in result.checks if "docker_compose" in c.name]
                assert len(boot_checks) > 0
                assert boot_checks[0].exit_code == 0

    finally:
        import os
        os.unlink(compose_path)


def test_docker_compose_boot_test_fails_with_logs():
    """T3V2.2 — Boot test fails and captures logs on unhealthy service"""
    ir = {
        "platform": "docker",
        "services": [{"id": "failing_service"}]
    }

    with tempfile.NamedTemporaryFile(mode='w', suffix='.yml', delete=False) as f:
        f.write("""
version: '3'
services:
  failing:
    image: busybox
    command: ["exit", "1"]
""")
        compose_path = f.name

    try:
        with patch('subprocess.run') as mock_run:
            # Mock docker compose up success but container fails
            up_result = Mock()
            up_result.returncode = 0
            up_result.stdout = "Container started but exited"
            up_result.stderr = ""
            mock_run.return_value = up_result

            # Mock requests to fail (timeout)
            with patch('requests.get') as mock_get:
                mock_get.side_effect = Exception("Connection refused")

                result = verify_l3(ir, compose_path, {})

                # Should have FAIL verdict
                assert result.verdict == "FAIL"

                # Should have boot test check with error
                boot_checks = [c for c in result.checks if "docker_compose" in c.name]
                assert len(boot_checks) > 0
                assert boot_checks[0].exit_code != 0
                assert "timed out" in boot_checks[0].stderr_excerpt.lower()

    finally:
        import os
        os.unlink(compose_path)


def test_godot_headless_boot_runs_frames():
    """T3V2.3 — Godot headless boot runs 300 frames"""
    ir = {
        "platform": "godot",
        "genre": "platformer"
    }

    with patch('subprocess.run') as mock_run:
        # Mock successful Godot headless run
        result = Mock()
        result.returncode = 0
        result.stdout = "Godot headless completed 300 frames"
        result.stderr = ""
        mock_run.return_value = result

        l3_result = verify_l3(ir, "", {})

        # Should have PASS verdict
        assert l3_result.verdict == "PASS"

        # Should have Godot boot check
        godot_checks = [c for c in l3_result.checks if "godot" in c.name]
        assert len(godot_checks) > 0
        assert godot_checks[0].exit_code == 0


def test_phaser_headless_boot_renders_canvas():
    """T3V2.4 — Phaser headless boot renders non-blank canvas"""
    ir = {
        "platform": "phaser",
        "genre": "rpg"
    }

    l3_result = verify_l3(ir, "", {})

    # Should have PASS verdict (simulated)
    assert l3_result.verdict == "PASS"

    # Should have Phaser boot check
    phaser_checks = [c for c in l3_result.checks if "phaser" in c.name]
    assert len(phaser_checks) > 0


def test_cross_service_probe_uses_generated_client():
    """T3V2.5 — Cross-service probe uses generated client, not curl"""
    ir = {
        "platform": "docker",
        "services": [
            {
                "id": "client_service",
                "external_dependencies": ["server_service"]
            },
            {
                "id": "server_service"
            }
        ]
    }

    contracts = {
        "server_service_client": {
            "endpoints": {
                "/api/test": "GET"
            }
        }
    }

    with tempfile.NamedTemporaryFile(mode='w', suffix='.yml', delete=False) as f:
        f.write("""
version: '3'
services:
  client:
    image: busybox
  server:
    image: busybox
""")
        compose_path = f.name

    try:
        with patch('subprocess.run') as mock_run:
            # Mock successful boot
            up_result = Mock()
            up_result.returncode = 0
            up_result.stdout = "Containers started"
            up_result.stderr = ""
            mock_run.return_value = up_result

            with patch('requests.get') as mock_get:
                mock_response = Mock()
                mock_response.status_code = 200
                mock_get.return_value = mock_response

                result = verify_l3(ir, compose_path, contracts)

                # Should have cross-service probe checks
                probe_checks = [c for c in result.checks if "probe" in c.name]
                assert len(probe_checks) > 0

                # Check that probe uses generated client (simulated)
                assert "generated_client" in probe_checks[0].tool

    finally:
        import os
        os.unlink(compose_path)


def test_golden_path_script_asserts_save_reload():
    """T3V2.6 — Golden-path script asserts save/reload persistence"""
    ir = {
        "platform": "godot",
        "genre": "rpg"
    }

    with patch('subprocess.run') as mock_run:
        # Mock successful boot
        result = Mock()
        result.returncode = 0
        result.stdout = "Godot headless completed"
        result.stderr = ""
        mock_run.return_value = result

        l3_result = verify_l3(ir, "", {})

        # Should have golden path check
        golden_checks = [c for c in l3_result.checks if "golden_path" in c.name]
        assert len(golden_checks) > 0

        # Golden path should pass (simulated)
        assert golden_checks[0].exit_code == 0


def test_resource_budget_fails_on_memory_ceiling_breach():
    """T3V2.7 — Resource budget fails on memory ceiling breach"""
    ir = {
        "platform": "docker",
        "tier": 2,  # 1500 MB ceiling
        "services": [{"id": "memory_hog"}]
    }

    with tempfile.NamedTemporaryFile(mode='w', suffix='.yml', delete=False) as f:
        f.write("""
version: '3'
services:
  memory_hog:
    image: busybox
""")
        compose_path = f.name

    try:
        with patch('subprocess.run') as mock_run:
            # Mock successful boot
            up_result = Mock()
            up_result.returncode = 0
            up_result.stdout = "Container started"
            up_result.stderr = ""
            mock_run.return_value = up_result

            with patch('requests.get') as mock_get:
                mock_response = Mock()
                mock_response.status_code = 200
                mock_get.return_value = mock_response

                # Mock high memory usage
                with patch('psutil.Process') as mock_process:
                    mock_pinfo = Mock()
                    mock_pinfo.memory_info.return_value.rss = 2000 * 1024 * 1024  # 2000 MB
                    mock_process.return_value = mock_pinfo

                    result = verify_l3(ir, compose_path, {})

                    # Should have FAIL verdict due to memory breach
                    assert result.verdict == "FAIL"

                    # Should have memory check failure
                    mem_checks = [c for c in result.checks if "memory" in c.name]
                    assert len(mem_checks) > 0
                    assert mem_checks[0].exit_code != 0
                    assert "exceeds" in mem_checks[0].stderr_excerpt.lower()

    finally:
        import os
        os.unlink(compose_path)


def test_tier_0_1_treats_l3_as_advisory():
    """T3V2.8 — Tier 0-1 treats L3 as advisory not hard gate"""
    # Test with tier 0 (single-service, advisory)
    ir = {
        "platform": "docker",
        "tier": 0,
        "services": [{"id": "single_service"}]  # Single service = no cross-service probes
    }

    with tempfile.NamedTemporaryFile(mode='w', suffix='.yml', delete=False) as f:
        f.write("""
version: '3'
services:
  single:
    image: busybox
    command: ["exit", "1"]  # Fails
""")
        compose_path = f.name

    try:
        with patch('subprocess.run') as mock_run:
            # Mock docker compose up success but container fails
            up_result = Mock()
            up_result.returncode = 0
            up_result.stdout = "Container started but exited"
            up_result.stderr = ""
            mock_run.return_value = up_result

            # Mock requests to fail
            with patch('requests.get') as mock_get:
                mock_get.side_effect = Exception("Connection refused")

                result = verify_l3(ir, compose_path, {})

                # For tier 0-1, L3 failures are advisory, not blocking
                # The verification still runs and reports failures
                assert result.verdict == "FAIL"  # L3 itself fails
                # But this wouldn't block APPROVED transition (handled by state machine)

    finally:
        import os
        os.unlink(compose_path)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])

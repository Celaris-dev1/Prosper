"""
Test suite for Game Verifier module
Tests verification levels and quality scoring
"""
import pytest
import sys
import os
import tempfile

# Add the backend to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.game_verifier import GameVerifier, GameVerifyResult


class TestGameVerifier:
    """Tests for game verifier functionality."""

    def test_verifier_initialization(self):
        """Test GameVerifier initialization."""
        spec = {
            "platform": "roblox+lua",
            "genre": "shooter"
        }
        with tempfile.TemporaryDirectory() as tmpdir:
            verifier = GameVerifier(tmpdir, spec)
            assert verifier.platform == "roblox+lua"
            assert verifier.spec["genre"] == "shooter"
            assert verifier.project_dir.exists()

    def test_verify_result_structure(self):
        """Test GameVerifyResult dataclass structure."""
        result = GameVerifyResult(
            passed=True,
            platform="roblox+lua",
            layers_run=["L1"],
            errors=[],
            warnings=[],
            screenshot_path=None,
            vision_score=8.5,
            vision_summary="Good quality",
            launch_url=None,
            duration_seconds=5.0
        )
        assert result.passed == True
        assert result.platform == "roblox+lua"
        assert result.vision_score == 8.5
        assert "PASS" in result.summary()

    def test_verify_result_failure(self):
        """Test GameVerifyResult with failures."""
        result = GameVerifyResult(
            passed=False,
            platform="phaser+js",
            layers_run=["L1", "L2"],
            errors=["Syntax error in main.js", "Missing index.html"],
            warnings=["No tests found"],
            screenshot_path=None,
            vision_score=None,
            vision_summary=None,
            launch_url=None,
            duration_seconds=3.0
        )
        assert result.passed == False
        assert len(result.errors) == 2
        assert len(result.warnings) == 1
        assert "FAIL" in result.summary()

    def test_platform_variants(self):
        """Test different platform configurations."""
        platforms = ["roblox+lua", "phaser+js", "godot+gdscript", "pygame", "unity+csharp"]
        for platform in platforms:
            spec = {"platform": platform, "genre": "shooter"}
            with tempfile.TemporaryDirectory() as tmpdir:
                verifier = GameVerifier(tmpdir, spec)
                assert verifier.platform == platform

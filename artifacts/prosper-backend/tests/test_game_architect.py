"""
Test suite for Game Architect module
Tests platform and genre detection, game spec generation
"""
import pytest
import sys
import os

# Add the backend to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.game_architect import (
    _detect_platform, _detect_genre, _detect_multiplayer,
    get_monetization_manager, get_datastore_architect,
    get_anticheat_generator, get_subscription_system,
    get_regional_pricing, get_live_ops_planner
)


class TestGameArchitect:
    """Tests for game architect functionality."""

    def test_platform_detection_roblox(self):
        """Test Roblox platform detection."""
        platform = _detect_platform("A Roblox tycoon game where players build factories")
        assert "roblox+lua" in platform

    def test_platform_detection_phaser(self):
        """Test Phaser platform detection."""
        platform = _detect_platform("A web-based browser game using Phaser 3")
        assert "phaser+js" in platform

    def test_platform_detection_godot(self):
        """Test Godot platform detection."""
        platform = _detect_platform("A 2D platformer game made with Godot 4")
        assert "godot+gdscript" in platform

    def test_platform_detection_pygame(self):
        """Test Pygame platform detection."""
        platform = _detect_platform("A Python game using Pygame library")
        assert "pygame" in platform

    def test_platform_detection_unity(self):
        """Test Unity platform detection."""
        platform = _detect_platform("A Unity game with C# scripts")
        assert "unity+csharp" in platform

    def test_genre_detection_shooter(self):
        """Test shooter genre detection."""
        genre = _detect_genre("A first-person shooter game with guns and enemies")
        assert genre == "shooter"

    def test_genre_detection_platformer(self):
        """Test platformer genre detection."""
        genre = _detect_genre("A 2D platformer with jumping and obstacles")
        assert genre == "platformer"

    def test_genre_detection_rpg(self):
        """Test RPG genre detection."""
        genre = _detect_genre("A role-playing game with quests and leveling up")
        assert genre == "rpg"

    def test_multiplayer_detection(self):
        """Test multiplayer game detection."""
        is_multi = _detect_multiplayer("A multiplayer battle royale game")
        assert is_multi == True

    def test_singleplayer_detection(self):
        """Test singleplayer game detection."""
        is_multi = _detect_multiplayer("A solo puzzle game")
        assert is_multi == False

    def test_monetization_manager_import(self):
        """Test monetization manager import."""
        manager = get_monetization_manager()
        assert manager is not None

    def test_datastore_architect_import(self):
        """Test datastore architect import."""
        architect = get_datastore_architect()
        assert architect is not None

    def test_anticheat_generator_import(self):
        """Test anticheat generator import."""
        generator = get_anticheat_generator()
        assert generator is not None

    def test_subscription_system_import(self):
        """Test subscription system import."""
        system = get_subscription_system()
        assert system is not None

    def test_regional_pricing_import(self):
        """Test regional pricing import."""
        pricing = get_regional_pricing()
        assert pricing is not None

    def test_live_ops_planner_import(self):
        """Test live ops planner import."""
        planner = get_live_ops_planner()
        assert planner is not None

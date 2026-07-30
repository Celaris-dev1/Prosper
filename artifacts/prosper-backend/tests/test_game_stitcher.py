"""
Test suite for Game Stitcher module
Tests file extraction and project structure validation
"""
import pytest
import sys
import os
import tempfile
import shutil

# Add the backend to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.game_stitcher import GameStitcher


class TestGameStitcher:
    """Tests for game stitcher functionality."""

    def test_stitcher_initialization(self):
        """Test GameStitcher initialization."""
        spec = {
            "platform": "roblox+lua",
            "genre": "shooter",
            "title": "TestGame"
        }
        files = {
            "ServerScriptService/GameManager.server.lua": "local GameManager = {}",
            "ReplicatedStorage/Remotes.lua": "local Remotes = {}"
        }
        with tempfile.TemporaryDirectory() as tmpdir:
            stitcher = GameStitcher(spec, files, tmpdir)
            assert stitcher.platform == "roblox+lua"
            assert stitcher.title == "TestGame"

    def test_roblox_file_structure(self):
        """Test Roblox file structure stitching."""
        spec = {
            "platform": "roblox+lua",
            "genre": "shooter",
            "title": "TestShooter"
        }
        files = {
            "ServerScriptService/GameManager.server.lua": "local GameManager = {}",
            "ReplicatedStorage/Remotes.lua": "local Remotes = {}",
            "StarterPlayerScripts/LocalMain.client.lua": "local LocalMain = {}"
        }
        with tempfile.TemporaryDirectory() as tmpdir:
            stitcher = GameStitcher(spec, files, tmpdir)
            result = stitcher.stitch()
            assert os.path.exists(result)
            assert os.path.exists(os.path.join(result, "ServerScriptService", "GameManager.server.lua"))
            assert os.path.exists(os.path.join(result, "ReplicatedStorage", "Remotes.lua"))
            assert os.path.exists(os.path.join(result, "StarterPlayerScripts", "LocalMain.client.lua"))

    def test_phaser_file_structure(self):
        """Test Phaser file structure stitching."""
        spec = {
            "platform": "phaser+js",
            "genre": "platformer",
            "title": "TestPlatformer"
        }
        files = {
            "src/main.js": "import Phaser from 'phaser';",
            "src/GameScene.js": "export default class GameScene extends Phaser.Scene {}"
        }
        with tempfile.TemporaryDirectory() as tmpdir:
            stitcher = GameStitcher(spec, files, tmpdir)
            result = stitcher.stitch()
            assert os.path.exists(result)
            assert os.path.exists(os.path.join(result, "src", "main.js"))
            assert os.path.exists(os.path.join(result, "src", "GameScene.js"))

    def test_godot_file_structure(self):
        """Test Godot file structure stitching."""
        spec = {
            "platform": "godot+gdscript",
            "genre": "rpg",
            "title": "TestRPG"
        }
        files = {
            "Player.gd": "extends KinematicBody2D",
            "Game.tscn": "[gd_scene load_steps=2 format=2]"
        }
        with tempfile.TemporaryDirectory() as tmpdir:
            stitcher = GameStitcher(spec, files, tmpdir)
            result = stitcher.stitch()
            assert os.path.exists(result)
            assert os.path.exists(os.path.join(result, "Player.gd"))
            assert os.path.exists(os.path.join(result, "Game.tscn"))

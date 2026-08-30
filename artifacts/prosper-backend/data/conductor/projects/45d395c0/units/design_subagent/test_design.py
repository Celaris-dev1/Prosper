"""
Unit tests for the DesignSubagent.
"""

import unittest
from design import (
    DesignSubagent,
    ColorPalette,
    HUDLayout,
    Typography,
    AssetPrompts,
    DesignConfig
)


class TestDesignSubagent(unittest.TestCase):

    def setUp(self) -> None:
        self.agent = DesignSubagent()

    def test_palette_validation(self):
        """Palette must have valid hex colors."""
        self.agent.get_palette().validate()
        with self.assertRaises(ValueError):
            ColorPalette(
                primary="red",
                secondary="#FF4081",
                accent="#FFD740",
                background="#0E0E10",
                text_light="#FFFFFF",
                text_dark="#1A1A1A",
                danger="#FF1744",
                success="#00E676"
            ).validate()

    def test_hud_validation(self):
        """HUD positions must be within [0,1]."""
        self.agent.get_hud().validate()
        with self.assertRaises(ValueError):
            HUDLayout(
                health_bar_position=(1.5, 0.5),
                ammo_counter_position=(0.1, 0.1),
                score_position=(0.9, 0.1),
                minimap_position=(0.9, 0.9)
            ).validate()

    def test_typography_validation(self):
        """Typography sizes must be positive integers."""
        self.agent.get_typography().validate()
        with self.assertRaises(ValueError):
            Typography(
                font_family="Arial",
                title_size=0,
                header_size=32,
                body_size=18,
                small_size=12
            ).validate()

    def test_asset_prompts_validation(self):
        """Asset prompts must be non-empty."""
        self.agent.get_asset_prompts().validate()
        with self.assertRaises(ValueError):
            AssetPrompts(
                character_sheet="",
                enemy_sheet="enemy",
                weapon_icons="weapon",
                environment_tiles="env",
                ui_elements="ui"
            ).validate()

    def test_generate_config(self):
        """Config should contain all components."""
        config = self.agent.generate_config()
        self.assertIsInstance(config, DesignConfig)
        self.assertIsInstance(config.palette, ColorPalette)
        self.assertIsInstance(config.hud, HUDLayout)
        self.assertIsInstance(config.typography, Typography)
        self.assertIsInstance(config.asset_prompts, AssetPrompts)

    def test_generate_json(self):
        """JSON output should be valid and contain expected keys."""
        json_str = self.agent.generate_json()
        import json
        data = json.loads(json_str)
        self.assertIn("palette", data)
        self.assertIn("hud", data)
        self.assertIn("typography", data)
        self.assertIn("asset_prompts", data)

    def test_unsupported_genre(self):
        """Should raise ValueError for unsupported genre."""
        with self.assertRaises(ValueError):
            DesignSubagent(genre="rpg")


if __name__ == "__main__":
    unittest.main()
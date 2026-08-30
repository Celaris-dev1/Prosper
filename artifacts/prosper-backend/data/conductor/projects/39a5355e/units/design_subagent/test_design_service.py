"""
Unit tests for the DesignSystem service.
"""

import unittest
from design_service import DesignSystem


class TestDesignSystem(unittest.TestCase):
    """Test cases for DesignSystem."""

    def setUp(self):
        self.ds = DesignSystem()

    def test_palette_has_required_keys(self):
        required = [
            "background_dark",
            "primary",
            "secondary",
            "accent",
            "player",
            "enemy",
            "gem",
            "flag",
            "platform",
            "text_primary",
        ]
        palette = self.ds.get_palette()
        for key in required:
            self.assertIn(key, palette)

    def test_typography_has_font_family(self):
        typo = self.ds.get_typography()
        self.assertEqual(typo["font_family"], "Orbitron")

    def test_hud_layout_has_score_position(self):
        layout = self.ds.get_hud_layout()
        self.assertIn("score", layout)
        self.assertIn("x", layout["score"])
        self.assertIn("y", layout["score"])

    def test_asset_prompts_has_player(self):
        prompts = self.ds.get_asset_prompts()
        self.assertIn("player", prompts)
        self.assertTrue(len(prompts["player"]) > 10)

    def test_full_spec_structure(self):
        spec = self.ds.get_full_spec()
        self.assertEqual(spec["genre"], "neon_platformer")
        self.assertIn("palette", spec)
        self.assertIn("typography", spec)
        self.assertIn("hud_layout", spec)
        self.assertIn("asset_prompts", spec)

    def test_invalid_genre_raises_error(self):
        with self.assertRaises(ValueError):
            DesignSystem(genre="fantasy")


if __name__ == "__main__":
    unittest.main()
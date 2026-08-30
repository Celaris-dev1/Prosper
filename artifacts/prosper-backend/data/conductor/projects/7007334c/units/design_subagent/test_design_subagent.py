"""
Unit tests for DesignSubagent.
"""

import unittest
from design_subagent import DesignSubagent


class TestDesignSubagent(unittest.TestCase):

    def setUp(self):
        self.agent = DesignSubagent()

    def test_get_color_palette_valid(self):
        palette = self.agent.get_color_palette("neon_platformer")
        self.assertEqual(palette.primary, "#00FFFF")
        self.assertEqual(palette.background, "#0A0A1A")

    def test_get_color_palette_invalid_genre(self):
        with self.assertRaises(ValueError):
            self.agent.get_color_palette("unknown")

    def test_get_color_palette_type_error(self):
        with self.assertRaises(TypeError):
            self.agent.get_color_palette(123)

    def test_get_hud_layout_valid(self):
        hud = self.agent.get_hud_layout(1920, 1080)
        self.assertEqual(hud.score_position, (96, 96))
        self.assertEqual(hud.font_size, 32)

    def test_get_hud_layout_invalid_dimensions(self):
        with self.assertRaises(ValueError):
            self.agent.get_hud_layout(0, 100)
        with self.assertRaises(TypeError):
            self.agent.get_hud_layout("1920", 1080)

    def test_get_typography_valid(self):
        typo = self.agent.get_typography("neon")
        self.assertEqual(typo.font_family, "Orbitron, sans-serif")
        self.assertEqual(typo.weight, "bold")

    def test_get_typography_invalid_mood(self):
        with self.assertRaises(ValueError):
            self.agent.get_typography("vaporwave")

    def test_generate_asset_prompts(self):
        prompts = self.agent.generate_asset_prompts("hero", "city", "neon")
        self.assertEqual(len(prompts), 5)
        self.assertIn("hero", prompts[0])

    def test_generate_asset_prompts_empty(self):
        with self.assertRaises(ValueError):
            self.agent.generate_asset_prompts("", "city", "neon")

    def test_generate_asset_prompts_type_error(self):
        with self.assertRaises(TypeError):
            self.agent.generate_asset_prompts("hero", 123, "neon")


if __name__ == "__main__":
    unittest.main()
"""
Unit tests for the design_spec module.
"""

import unittest
from design_spec import get_design_spec, COLOR_PALETTE, TYPOGRAPHY, HUD_LAYOUT, ASSET_PROMPTS

class TestDesignSpec(unittest.TestCase):
    def setUp(self):
        self.spec = get_design_spec()

    def test_spec_structure(self):
        self.assertIn("version", self.spec)
        self.assertIn("palette", self.spec)
        self.assertIn("typography", self.spec)
        self.assertIn("hud_layout", self.spec)
        self.assertIn("asset_prompts", self.spec)

    def test_palette_colors(self):
        for color in COLOR_PALETTE.values():
            self.assertRegex(color, r"^#[0-9a-fA-F]{6}$")

    def test_typography_sizes(self):
        sizes = TYPOGRAPHY["sizes"]
        self.assertIn("h1", sizes)
        self.assertIn("h2", sizes)
        self.assertIn("h3", sizes)
        self.assertIn("body", sizes)
        self.assertIn("small", sizes)
        self.assertIn("tiny", sizes)
        for size in sizes.values():
            self.assertIsInstance(size, int)
            self.assertGreater(size, 0)

    def test_hud_layout_coordinates(self):
        for element, config in HUD_LAYOUT.items():
            self.assertIn("x", config)
            self.assertIn("y", config)
            self.assertGreaterEqual(config["x"], 0.0)
            self.assertLessEqual(config["x"], 1.0)
            self.assertGreaterEqual(config["y"], 0.0)
            self.assertLessEqual(config["y"], 1.0)

    def test_asset_prompts(self):
        self.assertGreater(len(ASSET_PROMPTS), 0)
        for key, prompt in ASSET_PROMPTS.items():
            self.assertIsInstance(key, str)
            self.assertIsInstance(prompt, str)
            self.assertTrue(prompt.strip())

if __name__ == "__main__":
    unittest.main()
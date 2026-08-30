"""Unit tests for the Design Subagent."""

import unittest
import json
from design import get_design, get_palette, get_hud, get_typography, get_asset_prompts, GENRES

class TestDesign(unittest.TestCase):
    def test_get_design_default(self):
        design = get_design("unknown")
        self.assertEqual(design, GENRES["fantasy"])

    def test_get_design_fantasy(self):
        design = get_design("fantasy")
        self.assertEqual(design, GENRES["fantasy"])

    def test_get_palette(self):
        palette = get_palette("sci-fi")
        self.assertEqual(palette["primary"], "#00E5FF")

    def test_get_hud(self):
        hud = get_hud("modern")
        self.assertEqual(hud["layout"], "minimal")

    def test_get_typography(self):
        typo = get_typography("fantasy")
        self.assertIn("font_family", typo)

    def test_get_asset_prompts(self):
        prompts = get_asset_prompts("sci-fi")
        self.assertIsInstance(prompts, list)
        self.assertGreater(len(prompts), 0)

    def test_case_insensitive(self):
        design = get_design("FANTASY")
        self.assertEqual(design, GENRES["fantasy"])

if __name__ == "__main__":
    unittest.main()

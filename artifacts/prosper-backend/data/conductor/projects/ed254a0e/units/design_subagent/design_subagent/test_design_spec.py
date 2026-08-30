"""
Unit tests for the design subagent.
"""

import unittest
import re
from design_subagent import generate_design_spec, validate_design_spec, DesignSpec


class TestDesignSpec(unittest.TestCase):

    def setUp(self):
        self.spec = generate_design_spec()

    def test_default_genre(self):
        self.assertEqual(self.spec.genre, "space_arcade")

    def test_palette_hex_codes(self):
        hex_pattern = re.compile(r'^#[0-9A-Fa-f]{6}$')
        for color in self.spec.palette.__dict__.values():
            self.assertRegex(color, hex_pattern)

    def test_hud_layout_within_bounds(self):
        for element in self.spec.hud_layout.__dict__.values():
            self.assertGreaterEqual(element["x"], 0)
            self.assertGreaterEqual(element["y"], 0)
            self.assertLessEqual(element["x"] + element["width"], 1920)
            self.assertLessEqual(element["y"] + element["height"], 1080)

    def test_asset_prompts_non_empty(self):
        for prompt in self.spec.asset_prompts.__dict__.values():
            self.assertTrue(prompt.strip())

    def test_validate_spec(self):
        self.assertTrue(validate_design_spec(self.spec))

    def test_invalid_genre(self):
        with self.assertRaises(ValueError):
            generate_design_spec("unknown_genre")

    def test_empty_genre(self):
        with self.assertRaises(ValueError):
            generate_design_spec("")

    def test_non_string_genre(self):
        with self.assertRaises(ValueError):
            generate_design_spec(123)


if __name__ == "__main__":
    unittest.main()
"""Unit tests for the design_spec module."""

import unittest
from design_subagent.design_spec import (
    DesignSpec,
    get_design_spec,
    PALETTES,
    TYPOGRAPHY,
    HUD_LAYOUT,
    ASSET_PROMPTS,
)


class TestDesignSpec(unittest.TestCase):
    def test_default_spec_valid(self):
        spec = get_design_spec()
        self.assertTrue(spec.validate())

    def test_all_palettes_valid(self):
        for palette_name in PALETTES:
            spec = get_design_spec(palette_name)
            self.assertTrue(spec.validate(), f"Palette {palette_name} failed validation")

    def test_invalid_palette_raises(self):
        with self.assertRaises(ValueError):
            get_design_spec("nonexistent")

    def test_hud_coordinates_within_bounds(self):
        spec = get_design_spec()
        for key, pos in spec.hud_layout.items():
            self.assertGreaterEqual(pos["x"], 0)
            self.assertLessEqual(pos["x"], 800)
            self.assertGreaterEqual(pos["y"], 0)
            self.assertLessEqual(pos["y"], 600)

    def test_typography_has_required_keys(self):
        spec = get_design_spec()
        self.assertIn("font_family", spec.typography)
        self.assertIn("sizes", spec.typography)
        self.assertIn("weights", spec.typography)
        self.assertIn("line_height", spec.typography)

    def test_asset_prompts_are_strings(self):
        spec = get_design_spec()
        for prompt in spec.asset_prompts.values():
            self.assertIsInstance(prompt, str)

    def test_to_dict_contains_all_sections(self):
        spec = get_design_spec()
        d = spec.to_dict()
        self.assertIn("palette_name", d)
        self.assertIn("palette", d)
        self.assertIn("typography", d)
        self.assertIn("hud_layout", d)
        self.assertIn("asset_prompts", d)


if __name__ == "__main__":
    unittest.main()
"""Tests for the design service."""

import unittest

from design_subagent import (
    get_design_spec,
    get_all_design_specs,
    generate_asset_prompt,
    ALLOWED_GENRES,
)


class TestDesignService(unittest.TestCase):
    def test_get_design_spec_valid_genre(self):
        spec = get_design_spec("sci-fi")
        self.assertEqual(spec.genre, "sci-fi")
        self.assertEqual(spec.palette.primary, "#00BFFF")
        self.assertEqual(spec.hud.minimap_position, "bottom-left")
        self.assertEqual(spec.typography.font_family, "Orbitron, sans-serif")

    def test_get_design_spec_case_insensitive(self):
        spec = get_design_spec("SCI-FI")
        self.assertEqual(spec.genre, "sci-fi")

    def test_get_design_spec_invalid_genre(self):
        with self.assertRaises(ValueError):
            get_design_spec("unknown")

    def test_get_design_spec_empty_genre(self):
        with self.assertRaises(ValueError):
            get_design_spec("")

    def test_get_all_design_specs_contains_all_genres(self):
        specs = get_all_design_specs()
        self.assertEqual(set(specs.keys()), ALLOWED_GENRES)

    def test_all_specs_have_required_fields(self):
        for genre, spec in get_all_design_specs().items():
            self.assertTrue(spec.palette.primary)
            self.assertTrue(spec.palette.secondary)
            self.assertTrue(spec.palette.accent)
            self.assertTrue(spec.palette.background)
            self.assertTrue(spec.palette.text)
            self.assertTrue(spec.hud.minimap_position)
            self.assertTrue(spec.hud.health_bar_position)
            self.assertTrue(spec.typography.font_family)
            self.assertTrue(spec.asset_prompt.ship_prompt)
            self.assertTrue(spec.asset_prompt.environment_prompt)
            self.assertTrue(spec.asset_prompt.ui_prompt)

    def test_generate_asset_prompt_valid(self):
        prompt = generate_asset_prompt("Frigate", "sci-fi")
        self.assertIn("Frigate", prompt)
        self.assertIn("sci-fi", prompt)

    def test_generate_asset_prompt_invalid_ship_class(self):
        with self.assertRaises(ValueError):
            generate_asset_prompt("Unknown", "sci-fi")

    def test_generate_asset_prompt_invalid_genre(self):
        with self.assertRaises(ValueError):
            generate_asset_prompt("Frigate", "unknown")


if __name__ == "__main__":
    unittest.main()
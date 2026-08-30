"""Tests for the design subagent modules."""

import unittest

from design_subagent.design_system import (
    ColorPalette,
    Typography,
    HUDLayout,
    DesignSpec,
    get_design_spec,
)
from design_subagent.asset_prompts import (
    generate_turret_prompt,
    generate_enemy_prompt,
    generate_boss_prompt,
    generate_environment_prompt,
)


class TestColorPalette(unittest.TestCase):
    def test_hex_validity(self):
        palette = ColorPalette()
        self.assertTrue(palette.validate())

    def test_to_dict_flat(self):
        palette = ColorPalette()
        d = palette.to_dict()
        self.assertIn("primary", d)
        self.assertIn("danger", d)
        self.assertEqual(len(d["primary"]), 6)

    def test_custom_palette(self):
        palette = ColorPalette(primary="123456")
        self.assertEqual(palette.primary, "123456")
        self.assertTrue(palette.validate())


class TestTypography(unittest.TestCase):
    def test_sizes_positive(self):
        typo = Typography()
        for size in [typo.size_display, typo.size_h1, typo.size_h2,
                     typo.size_h3, typo.size_body, typo.size_small,
                     typo.size_tiny]:
            self.assertGreater(size, 0)

    def test_to_dict(self):
        typo = Typography()
        d = typo.to_dict()
        self.assertIn("font_heading", d)
        self.assertIn("size_body", d)


class TestHUDLayout(unittest.TestCase):
    def test_required_elements(self):
        hud = HUDLayout()
        self.assertTrue(hud.validate())

    def test_element_structure(self):
        hud = HUDLayout()
        for key, element in hud.to_dict().items():
            self.assertIn("anchor", element)
            self.assertIn("offset", element)
            self.assertIn("size", element)
            self.assertIn("alignment", element)


class TestDesignSpec(unittest.TestCase):
    def test_get_design_spec(self):
        spec = get_design_spec()
        self.assertIsInstance(spec, DesignSpec)
        self.assertTrue(spec.validate())

    def test_to_dict_nested(self):
        spec = get_design_spec()
        d = spec.to_dict()
        self.assertIn("palette", d)
        self.assertIn("typography", d)
        self.assertIn("hud", d)


class TestAssetPrompts(unittest.TestCase):
    def setUp(self):
        self.palette = ColorPalette()

    def test_turret_prompt(self):
        prompt = generate_turret_prompt("Sky Cannon", "cannon", 2, self.palette)
        self.assertIn("Sky Cannon", prompt)
        self.assertIn("cannon", prompt)
        self.assertIn("tier 2", prompt)

    def test_turret_prompt_invalid_tier(self):
        with self.assertRaises(ValueError):
            generate_turret_prompt("Test", "cannon", 5)

    def test_turret_prompt_empty_name(self):
        with self.assertRaises(ValueError):
            generate_turret_prompt("", "cannon", 1)

    def test_enemy_prompt(self):
        prompt = generate_enemy_prompt("Sky Raider", "raider", self.palette)
        self.assertIn("Sky Raider", prompt)
        self.assertIn("raider", prompt)

    def test_boss_prompt(self):
        prompt = generate_boss_prompt("Sky Tyrant", "siege", self.palette)
        self.assertIn("Sky Tyrant", prompt)
        self.assertIn("siege", prompt)

    def test_environment_prompt(self):
        prompt = generate_environment_prompt("sky_island", self.palette)
        self.assertIn("sky_island", prompt)

    def test_sanitization(self):
        # Input with special characters should be cleaned
        prompt = generate_turret_prompt("Test; DROP TABLE", "cannon", 1)
        self.assertNotIn(";", prompt)
        self.assertNotIn("DROP", prompt)


if __name__ == "__main__":
    unittest.main()
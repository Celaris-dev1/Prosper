"""
Unit tests for the DesignSubagent service.
"""

import unittest
from design_subagent import DesignSubagent


class TestDesignSubagent(unittest.TestCase):

    def setUp(self):
        self.sub = DesignSubagent()

    def test_default_genre_is_classic(self):
        self.assertEqual(self.sub.genre, "classic")

    def test_set_valid_genre(self):
        self.sub.genre = "retro"
        self.assertEqual(self.sub.genre, "retro")

    def test_set_invalid_genre_raises_value_error(self):
        with self.assertRaises(ValueError):
            self.sub.genre = "unknown"

    def test_set_non_string_genre_raises_type_error(self):
        with self.assertRaises(TypeError):
            self.sub.genre = 123

    def test_palette_contains_required_keys(self):
        palette = self.sub.get_palette("neon")
        for key in ["background", "snake_head", "snake_body", "food", "text", "accent"]:
            self.assertIn(key, palette)

    def test_palette_returns_copy(self):
        palette = self.sub.get_palette("classic")
        palette["background"] = "black"
        new_palette = self.sub.get_palette("classic")
        self.assertNotEqual(palette["background"], new_palette["background"])

    def test_hud_layout_contains_required_keys(self):
        hud = self.sub.get_hud_layout("minimal")
        for key in ["score_position", "score_font_size", "score_color", "board_border", "cell_padding"]:
            self.assertIn(key, hud)

    def test_typography_contains_required_keys(self):
        typo = self.sub.get_typography("retro")
        for key in ["font_family", "font_weight", "letter_spacing"]:
            self.assertIn(key, typo)

    def test_asset_prompts_is_list_of_strings(self):
        prompts = self.sub.get_asset_prompts("classic")
        self.assertIsInstance(prompts, list)
        for p in prompts:
            self.assertIsInstance(p, str)

    def test_get_all_design_contains_all_sections(self):
        design = self.sub.get_all_design("neon")
        self.assertIn("palette", design)
        self.assertIn("hud_layout", design)
        self.assertIn("typography", design)
        self.assertIn("asset_prompts", design)

    def test_get_all_design_consistency(self):
        design = self.sub.get_all_design("classic")
        self.assertEqual(design["palette"], self.sub.get_palette("classic"))
        self.assertEqual(design["hud_layout"], self.sub.get_hud_layout("classic"))
        self.assertEqual(design["typography"], self.sub.get_typography("classic"))
        self.assertEqual(design["asset_prompts"], self.sub.get_asset_prompts("classic"))

    def test_unsupported_genre_raises_for_all_methods(self):
        for method in [self.sub.get_palette, self.sub.get_hud_layout,
                       self.sub.get_typography, self.sub.get_asset_prompts,
                       self.sub.get_all_design]:
            with self.assertRaises(ValueError):
                method("bogus")


if __name__ == "__main__":
    unittest.main()
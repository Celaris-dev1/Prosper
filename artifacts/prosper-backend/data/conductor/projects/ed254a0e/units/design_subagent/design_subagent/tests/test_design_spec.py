"""Unit tests for the design subagent."""

import unittest
from design_subagent import (
    get_design_spec,
    get_color_palette,
    get_hud_layout,
    get_typography,
    get_asset_prompts,
)


class TestDesignSpec(unittest.TestCase):
    def test_default_genre(self):
        spec = get_design_spec()
        self.assertEqual(spec["genre"], "space")
        self.assertIn("palette", spec)
        self.assertIn("hud", spec)
        self.assertIn("typography", spec)
        self.assertIn("asset_prompts", spec)

    def test_known_genre(self):
        for genre in ["space", "arcade", "retro"]:
            spec = get_design_spec(genre)
            self.assertEqual(spec["genre"], genre)
            self.assertIsInstance(spec["palette"], dict)
            self.assertIsInstance(spec["hud"], dict)
            self.assertIsInstance(spec["typography"], dict)
            self.assertIsInstance(spec["asset_prompts"], list)

    def test_unknown_genre_raises(self):
        with self.assertRaises(ValueError):
            get_design_spec("unknown")

    def test_invalid_type_raises(self):
        with self.assertRaises(TypeError):
            get_design_spec(123)

    def test_palette_has_required_keys(self):
        palette = get_color_palette("space")
        for key in ["background", "primary", "secondary", "accent", "text", "danger", "success"]:
            self.assertIn(key, palette)

    def test_hud_has_required_keys(self):
        hud = get_hud_layout("arcade")
        for key in ["score_position", "score_font_size", "score_color", "lives_position", "lives_icon", "lives_color", "pause_button", "pause_icon", "background_opacity"]:
            self.assertIn(key, hud)

    def test_typography_has_required_keys(self):
        typo = get_typography("retro")
        for key in ["font_family", "title_size", "subtitle_size", "body_size", "button_size", "line_height"]:
            self.assertIn(key, typo)

    def test_asset_prompts_nonempty(self):
        for genre in ["space", "arcade", "retro"]:
            prompts = get_asset_prompts(genre)
            self.assertGreater(len(prompts), 0)

    def test_asset_prompts_unknown_genre(self):
        with self.assertRaises(ValueError):
            get_asset_prompts("unknown")


if __name__ == "__main__":
    unittest.main()
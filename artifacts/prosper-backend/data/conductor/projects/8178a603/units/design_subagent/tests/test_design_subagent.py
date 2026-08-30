import unittest
from design_subagent import (
    DesignService,
    DesignSpec,
    ColorPalette,
    Typography,
    HUDLayout,
    AssetPrompts,
)

class TestDesignService(unittest.TestCase):
    def setUp(self):
        self.service = DesignService()

    def test_generate_design_fruit_catch(self):
        spec = self.service.generate_design("fruit_catch")
        self.assertIsInstance(spec, DesignSpec)
        self.assertEqual(spec.genre, "fruit_catch")
        self.assertIsInstance(spec.palette, ColorPalette)
        self.assertIsInstance(spec.typography, Typography)
        self.assertIsInstance(spec.hud_layout, HUDLayout)
        self.assertIsInstance(spec.asset_prompts, AssetPrompts)
        self.assertEqual(spec.palette.background, "#87CEEB")
        self.assertEqual(spec.typography.title_size, 48)
        self.assertEqual(spec.hud_layout.score_position, (0.05, 0.05))
        self.assertIn("basket", spec.asset_prompts.basket.lower())

    def test_generate_design_case_insensitive(self):
        spec = self.service.generate_design("FRUIT_CATCH")
        self.assertEqual(spec.genre, "fruit_catch")

    def test_generate_design_invalid_genre(self):
        with self.assertRaises(ValueError):
            self.service.generate_design("unknown")

    def test_generate_design_empty_genre(self):
        with self.assertRaises(ValueError):
            self.service.generate_design("")

    def test_generate_design_non_string(self):
        with self.assertRaises(ValueError):
            self.service.generate_design(123)

if __name__ == "__main__":
    unittest.main()
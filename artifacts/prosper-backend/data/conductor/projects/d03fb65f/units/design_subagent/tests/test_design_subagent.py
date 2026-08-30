import unittest
from design_subagent import ColorPalette, HUDLayout, Typography, generate_asset_prompts

class TestDesignSubagent(unittest.TestCase):

    def test_color_palette_default(self):
        cp = ColorPalette.default_crb()
        self.assertEqual(cp.primary, "#FFD700")
        self.assertEqual(cp.secondary, "#008000")
        self.assertEqual(cp.background, "#FFFFFF")

    def test_hud_layout_standard(self):
        hl = HUDLayout.standard_crb()
        self.assertEqual(hl.coin_counter_pos, (10, 10))
        self.assertEqual(hl.finish_line_pos, (300, 20))

    def test_typography_game(self):
        ty = Typography.game_typography()
        self.assertEqual(ty.font_family, "Arial")
        self.assertEqual(ty.font_sizes, {"title": 24, "body": 18})

    def test_generate_asset_prompts(self):
        prompts = generate_asset_prompts("default")
        self.assertIn("color_palette", prompts)
        self.assertIn("hud_layout", prompts)
        self.assertIn("typography", prompts)

if __name__ == '__main__':
    unittest.main()
import unittest
from design_subagent.models import ColorPalette, HUDLayout, Typography
from design_subagent.services import generate_asset_prompt

class TestDesignSubagent(unittest.TestCase):

    def test_color_palette(self):
        palette = ColorPalette.quantum_rush_default()
        self.assertEqual(palette.primary, "#3498db")
        self.assertEqual(palette.secondary, "#2ecc71")
        self.assertEqual(palette.background, "#2f4f4f")

    def test_hud_layout(self):
        layout = HUDLayout.standard_hud()
        self.assertEqual(layout.font_size, 24)
        self.assertEqual(layout.margin, 10)
        self.assertEqual(layout.alignment, "left")

    def test_typography(self):
        typo = Typography.game_typography()
        self.assertEqual(typo.font_family, "Arial")
        self.assertEqual(typo.font_sizes["title"], 36)
        self.assertEqual(typo.font_sizes["body"], 18)

    def test_generate_asset_prompt(self):
        typo = Typography.game_typography()
        palette = ColorPalette.quantum_rush_default()
        layout = HUDLayout.standard_hud()
        prompt = generate_asset_prompt(typo, palette, layout)
        self.assertIn(typo.font_family, prompt)
        self.assertIn(palette.primary, prompt)
        self.assertIn(str(layout.font_size), prompt)

if __name__ == '__main__':
    unittest.main()
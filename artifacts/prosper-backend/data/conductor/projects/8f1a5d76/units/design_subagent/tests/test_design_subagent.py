import unittest
from design_subagent.services import DesignService
from design_subagent.models import ColorPalette, HUDLayout, Typography

class TestDesignSubagent(unittest.TestCase):

    def test_color_palette_default(self):
        palette = ColorPalette.space_defender_default()
        self.assertEqual(palette.primary, "#3498db")
        self.assertEqual(palette.secondary, "#2ecc71")
        self.assertEqual(palette.background, "#2c3e50")

    def test_hud_layout_retro(self):
        layout = HUDLayout.retro_arcade()
        self.assertEqual(layout.font_size, 24)
        self.assertEqual(layout.font_family, "Arial")
        self.assertEqual(layout.layout_style, "classic")

    def test_typography_game_title(self):
        typography = Typography.game_title()
        self.assertEqual(typography.font, "Comic Sans MS")
        self.assertEqual(typography.size, 48)
        self.assertEqual(typography.color, "#ffffff")

    def test_design_service_generate(self):
        package = DesignService.generate_design_package()
        self.assertIn("color_palette", package)
        self.assertIn("hud_layout", package)
        self.assertIn("title_typography", package)

if __name__ == '__main__':
    unittest.main()
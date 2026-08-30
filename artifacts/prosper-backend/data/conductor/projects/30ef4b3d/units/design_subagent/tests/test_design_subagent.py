import unittest
from design_subagent.models import ColorPalette, HUDLayout, Typography
from design_subagent.services import DesignService

class TestDesignSubagent(unittest.TestCase):

    def test_color_palette_generation(self):
        palette = ColorPalette.genre_aware()
        self.assertEqual(palette.primary, "#2F4F4F")
        self.assertEqual(palette.secondary, "#6495ED")
        self.assertEqual(palette.background, "#000000")

    def test_hud_layout_default(self):
        layout = HUDLayout.default()
        self.assertEqual(layout.health_bar_position, "top-left")
        self.assertEqual(layout.energy_bar_position, "top-right")
        self.assertEqual(layout.score_position, "bottom-right")

    def test_typography_standard(self):
        typography = Typography.standard()
        self.assertEqual(typography.font_family, "Arial")
        self.assertEqual(typography.font_sizes, {"title": 24, "body": 12})

    def test_design_service_package(self):
        package = DesignService.generate_design_package()
        self.assertIsInstance(package["color_palette"], ColorPalette)
        self.assertIsInstance(package["hud_layout"], HUDLayout)
        self.assertIsInstance(package["typography"], Typography)

if __name__ == '__main__':
    unittest.main()
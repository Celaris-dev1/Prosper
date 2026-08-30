import unittest
from design_subagent.models import ColorPalette, HUDLayout, Typography

class TestModels(unittest.TestCase):

    def test_color_palette(self):
        palette = ColorPalette("test_primary", "test_secondary", "test_background")
        self.assertEqual(palette.primary, "test_primary")
        self.assertEqual(palette.secondary, "test_secondary")
        self.assertEqual(palette.background, "test_background")

    def test_hud_layout(self):
        layout = HUDLayout(30, 5, "right")
        self.assertEqual(layout.font_size, 30)
        self.assertEqual(layout.margin, 5)
        self.assertEqual(layout.alignment, "right")

    def test_typography(self):
        typography = Typography("TestFont", "italic")
        self.assertEqual(typography.font_family, "TestFont")
        self.assertEqual(typography.font_style, "italic")

if __name__ == '__main__':
    unittest.main()
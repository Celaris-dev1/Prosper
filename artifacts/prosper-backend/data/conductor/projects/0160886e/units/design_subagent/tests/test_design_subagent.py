import unittest
from design_subagent.services import generate_color_palette, validate_hud_layout, get_typography
from design_subagent.models import ColorPalette, HUDLayout, Typography

class TestDesignSubagent(unittest.TestCase):

    def test_generate_color_palette(self):
        palette = generate_color_palette()
        self.assertEqual(palette.primary, "#33CCFF")
        self.assertEqual(palette.secondary, "#FF69B4")
        self.assertEqual(palette.background, "#000000")

    def test_validate_hud_layout_valid(self):
        layout = HUDLayout("horizontal", 12, 5)
        self.assertTrue(validate_hud_layout(layout))

    def test_validate_hud_layout_invalid_type(self):
        layout = HUDLayout("invalid", 12, 5)
        with self.assertRaises(ValueError):
            validate_hud_layout(layout)

    def test_get_typography_default(self):
        typography = get_typography()
        self.assertEqual(typography.font_family, "Arial")
        self.assertEqual(typography.font_size, 14)
        self.assertEqual(typography.line_height, 1.2)

if __name__ == '__main__':
    unittest.main()
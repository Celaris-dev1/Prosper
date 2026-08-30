import unittest
from design_subagent.services import generate_color_palette, validate_hud_layout, get_typography_style
from design_subagent.models import ColorPalette, HUDLayout, Typography

class TestDesignSubagent(unittest.TestCase):

    def test_color_palette_generation(self):
        dark_palette = generate_color_palette("dark")
        self.assertEqual(dark_palette.primary, "#333")
        self.assertEqual(dark_palette.secondary, "#666")
        self.assertEqual(dark_palette.background, "#000")

        light_palette = generate_color_palette("light")
        self.assertEqual(light_palette.primary, "#FFF")
        self.assertEqual(light_palette.secondary, "#CCC")
        self.assertEqual(light_palette.background, "#FFF")

    def test_hud_layout_validation(self):
        valid_layout = HUDLayout("type1", 12, 5)
        self.assertTrue(validate_hud_layout(valid_layout))

        invalid_layout = HUDLayout("type2", 0, -1)
        self.assertFalse(validate_hud_layout(invalid_layout))

    def test_typography_style(self):
        modern_style = get_typography_style("modern")
        self.assertEqual(modern_style.font_family, "Arial")
        self.assertEqual(modern_style.font_size, 14)
        self.assertEqual(modern_style.color, "#000")

        classic_style = get_typography_style("classic")
        self.assertEqual(classic_style.font_family, "Verdana")
        self.assertEqual(classic_style.font_size, 12)
        self.assertEqual(classic_style.color, "#FFF")

if __name__ == '__main__':
    unittest.main()
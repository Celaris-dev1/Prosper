import unittest
from design_subagent.services import generate_color_palette, validate_hud_layout, check_typography_consistency
from design_subagent.models import ColorPalette, HUDLayout, Typography

class TestDesignSubagent(unittest.TestCase):

    def test_generate_color_palette_light(self):
        palette = generate_color_palette("light")
        self.assertEqual(palette.primary, "#FFFFFF")
        self.assertEqual(palette.secondary, "#CCCCCC")
        self.assertEqual(palette.background, "#000000")

    def test_validate_hud_layout_valid(self):
        layout = HUDLayout((10, 10), (20, 20), 24)
        self.assertTrue(validate_hud_layout(layout))

    def test_check_typography_consistency_match(self):
        typography = Typography("Arial", 24, "#000000")
        layout = HUDLayout((10, 10), (20, 20), 24)
        self.assertTrue(check_typography_consistency(typography, layout))

if __name__ == '__main__':
    unittest.main()
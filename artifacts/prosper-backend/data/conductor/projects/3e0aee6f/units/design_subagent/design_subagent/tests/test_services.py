import unittest
from design_subagent.services import generate_color_palette, validate_hud_layout, check_typography_consistency
from design_subagent.models import ColorPalette, HUDLayout, Typography

class TestDesignSubagentServices(unittest.TestCase):

    def test_generate_color_palette_desert(self):
        palette = generate_color_palette("desert")
        self.assertEqual(palette.primary, "#F7D2C4")
        self.assertEqual(palette.secondary, "#8B9467")
        self.assertEqual(palette.background, "#F5F5DC")

    def test_validate_hud_layout_horizontal(self):
        layout = HUDLayout("horizontal", 12, 10)
        self.assertTrue(validate_hud_layout(layout))

    def test_check_typography_consistency_valid(self):
        typography = Typography("Arial", 14, 1.5)
        self.assertTrue(check_typography_consistency(typography))

if __name__ == '__main__':
    unittest.main()
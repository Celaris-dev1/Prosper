from design_subagent.services import generate_color_palette, validate_hud_layout, check_typography_consistency
from design_subagent.models import ColorPalette, HUDLayout, Typography
import unittest

class TestDesignSubagentServices(unittest.TestCase):

    def test_generate_color_palette_dark(self):
        palette = generate_color_palette("dark")
        self.assertEqual(palette.primary, "#333")
        self.assertEqual(palette.secondary, "#666")
        self.assertEqual(palette.background, "#000")

    def test_validate_hud_layout_valid(self):
        layout = HUDLayout("type1", 12, 6)
        self.assertTrue(validate_hud_layout(layout))

    def test_check_typography_consistency_valid(self):
        typography = Typography("Arial", 14, 1.2)
        self.assertTrue(check_typography_consistency(typography))

if __name__ == '__main__':
    unittest.main()
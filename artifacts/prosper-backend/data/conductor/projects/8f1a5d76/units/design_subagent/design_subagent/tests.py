import unittest
from design_subagent.services import generate_color_palette, validate_hud_layout, check_typography_consistency
from design_subagent.models import ColorPalette, HUDLayout, Typography

class TestDesignSubagent(unittest.TestCase):

    def test_generate_color_palette_retro(self):
        palette = generate_color_palette("retro")
        self.assertEqual(palette.primary, "#FF69B4")
        self.assertEqual(palette.secondary, "#33CC33")
        self.assertEqual(palette.background, "#000000")

    def test_validate_hud_layout(self):
        layout = HUDLayout("top-right", "bottom-left", "top-left")
        self.assertTrue(validate_hud_layout(layout))

        # Test missing attribute
        class InvalidLayout:
            pass
        self.assertFalse(validate_hud_layout(InvalidLayout()))

    def test_check_typography_consistency(self):
        typography = Typography("Arial", 14, "#FFFFFF")
        self.assertTrue(check_typography_consistency(typography))

        typography_small = Typography("Arial", 10, "#FFFFFF")
        self.assertFalse(check_typography_consistency(typography_small))

if __name__ == '__main__':
    unittest.main()
import unittest
from design_subagent import generate_color_palette, validate_hud_layout, ensure_typography_consistency
from design_subagent.models import ColorPalette, HUDLayout, Typography

class TestDesignSubagent(unittest.TestCase):

    def test_generate_color_palette(self):
        palette = generate_color_palette("space")
        self.assertEqual(palette.primary, "#03055B")
        self.assertEqual(palette.secondary, "#FFFFFF")
        self.assertEqual(palette.background, "#000000")
        with self.assertRaises(ValueError):
            generate_color_palette("invalid")

    def test_validate_hud_layout(self):
        layout = HUDLayout("horizontal", 12, 5)
        self.assertTrue(validate_hud_layout(layout))
        with self.assertRaises(ValueError):
            validate_hud_layout(HUDLayout("invalid", 12, 5))
        with self.assertRaises(ValueError):
            validate_hud_layout(HUDLayout("horizontal", 5, 5))

    def test_ensure_typography_consistency(self):
        typography = Typography("Arial", {"header": 24, "body": 12})
        self.assertTrue(ensure_typography_consistency(typography))
        with self.assertRaises(ValueError):
            ensure_typography_consistency(Typography("Arial", [24, 12]))

if __name__ == '__main__':
    unittest.main()
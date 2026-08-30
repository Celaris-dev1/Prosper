import unittest
from design_subagent import generate_color_palette, validate_hud_layout, ensure_typography_consistency
from design_subagent.models import ColorPalette, HUDLayout, Typography

class TestDesignSubagent(unittest.TestCase):

    def test_generate_color_palette(self):
        palette = generate_color_palette("space")
        self.assertEqual(palette.primary, "#03055B")
        self.assertEqual(palette.secondary, "#FFFFFF")
        self.assertEqual(palette.background, "#000000")
        with self.assertRaises(NotImplementedError):
            generate_color_palette("other")

    def test_validate_hud_layout(self):
        valid_layout = HUDLayout("horizontal", 12, 10)
        self.assertTrue(validate_hud_layout(valid_layout))
        
        with self.assertRaises(ValueError):
            validate_hud_layout(HUDLayout("invalid", 12, 10))
        with self.assertRaises(ValueError):
            validate_hud_layout(HUDLayout("horizontal", 7, 10))
        with self.assertRaises(ValueError):
            validate_hud_layout(HUDLayout("horizontal", 12, 4))

    def test_ensure_typography_consistency(self):
        valid_typography = Typography("Arial", {"title": 18, "body": 12})
        self.assertTrue(ensure_typography_consistency(valid_typography))
        
        with self.assertRaises(ValueError):
            ensure_typography_consistency(Typography("Arial", {"title": 18}))
        with self.assertRaises(ValueError):
            ensure_typography_consistency(Typography("Arial", [18, 12]))

if __name__ == '__main__':
    unittest.main()
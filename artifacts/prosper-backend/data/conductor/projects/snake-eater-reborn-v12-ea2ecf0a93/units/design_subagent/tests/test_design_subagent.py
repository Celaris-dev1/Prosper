import unittest
from design_subagent import generate_color_palette, validate_hud_layout, check_typography_consistency
from design_subagent.models import ColorPalette, HUDLayout, Typography

class TestDesignSubagent(unittest.TestCase):

    def test_color_palette_generation(self):
        palette = generate_color_palette("survival")
        self.assertEqual(palette.primary, "#FFC107")
        self.assertEqual(palette.secondary, "#8BC34A")
        self.assertEqual(palette.background, "#212121")

    def test_hud_layout_validation(self):
        valid_layout = HUDLayout("horizontal", 12, 5)
        self.assertTrue(validate_hud_layout(valid_layout))
        
        with self.assertRaises(ValueError):
            validate_hud_layout(HUDLayout("invalid", 12, 5))
        
        with self.assertRaises(ValueError):
            validate_hud_layout(HUDLayout("horizontal", 5, 5))

    def test_typography_consistency(self):
        typography = Typography("Arial", 16, 20)
        self.assertTrue(check_typography_consistency(typography))
        
        with self.assertRaises(ValueError):
            check_typography_consistency(Typography("Arial", 16, 15))
    
if __name__ == '__main__':
    unittest.main()
import unittest
from design_subagent import generate_color_palette, validate_hud_layout, ensure_typography_consistency
from design_subagent.models import ColorPalette, HUDLayout, Typography

class TestDesignSubagent(unittest.TestCase):

    def test_color_palette_generation(self):
        palette = generate_color_palette("default")
        self.assertEqual(palette.primary, "#3498db")
        self.assertEqual(palette.secondary, "#2ecc71")
        self.assertEqual(palette.background, "#f1f1f1")
        
        with self.assertRaises(ValueError):
            generate_color_palette("unsupported")

    def test_hud_layout_validation(self):
        valid_layout = HUDLayout("type1", 14, 10)
        self.assertTrue(validate_hud_layout(valid_layout))
        
        invalid_layout = HUDLayout("type2", 10, 3)
        with self.assertRaises(ValueError):
            validate_hud_layout(invalid_layout)

    def test_typography_consistency(self):
        typo = Typography("Arial", 12, 2.5)
        adjusted_typo = ensure_typography_consistency(typo)
        self.assertEqual(adjusted_typo.font_size, 14)  # Adjusted to min
        self.assertEqual(adjusted_typo.line_height, 2)   # Adjusted to max

if __name__ == '__main__':
    unittest.main()
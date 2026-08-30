import unittest
from design_subagent.services import generate_color_palette, validate_hud_layout, ensure_typography_consistency
from design_subagent.models import ColorPalette, HUDLayout, Typography

class TestDesignSubagent(unittest.TestCase):

    def test_color_palette_generation(self):
        palette = generate_color_palette("space")
        self.assertEqual(palette.primary, "#03055B")
        self.assertEqual(palette.secondary, "#FFFFFF")
        self.assertEqual(palette.background, "#000000")

    def test_hud_layout_validation(self):
        layout = HUDLayout("type1", 12, 6)
        self.assertTrue(validate_hud_layout(layout))
        layout.font_size = 5
        self.assertFalse(validate_hud_layout(layout))

    def test_typography_consistency(self):
        typo = Typography("Arial", 16, 10)
        consistent_typo = ensure_typography_consistency(typo)
        self.assertGreaterEqual(consistent_typo.line_height, 16 * 1.2)

if __name__ == '__main__':
    unittest.main()
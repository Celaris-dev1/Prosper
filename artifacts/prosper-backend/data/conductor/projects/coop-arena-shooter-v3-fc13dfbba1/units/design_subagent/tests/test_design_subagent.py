import unittest
from design_subagent import generate_color_palette, validate_hud_layout, ensure_typography_consistency
from design_subagent.models import ColorPalette, HUDLayout, Typography

class TestDesignSubagent(unittest.TestCase):

    def test_color_palette_generation(self):
        palette = generate_color_palette()
        self.assertIsInstance(palette, ColorPalette)
        self.assertEqual(palette.primary, "#3498db")
        self.assertEqual(palette.secondary, "#2ecc71")
        self.assertEqual(palette.background, "#f1f1f1")

    def test_hud_layout_validation(self):
        valid_layout = HUDLayout("compact", 16, True)
        validate_hud_layout(valid_layout)  # Should not raise
        with self.assertRaises(ValueError):
            validate_hud_layout(HUDLayout("invalid", 16, True))
        with self.assertRaises(ValueError):
            validate_hud_layout(HUDLayout("compact", 10, True))

    def test_typography_consistency(self):
        typography = Typography("Open Sans", 16, "#000000")
        ensure_typography_consistency(typography)  # Should not raise
        with self.assertWarns(Warning):
            ensure_typography_consistency(Typography("Arial", 16, "#000000"))

if __name__ == '__main__':
    unittest.main()
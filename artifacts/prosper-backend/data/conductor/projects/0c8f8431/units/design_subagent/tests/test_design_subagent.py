import unittest
from design_subagent import generate_color_palette, validate_hud_layout, ensure_typography_consistency
from design_subagent.models import ColorPalette, HUDLayout, Typography

class TestDesignSubagent(unittest.TestCase):

    def test_default_color_palette(self):
        palette = generate_color_palette()
        self.assertEqual(palette.primary, "#3498db")
        self.assertEqual(palette.secondary, "#f1c40f")
        self.assertEqual(palette.background, "#2c3e50")

    def test_validate_hud_layout(self):
        layout = HUDLayout("Arial", "Arial Bold", 24)
        self.assertTrue(validate_hud_layout(layout))
        with self.assertRaises(ValueError):
            validate_hud_layout(HUDLayout(123, "Arial Bold", 24))

    def test_ensure_typography_consistency(self):
        typography = Typography("Courier New", 36, "#ffffff")
        layout = HUDLayout("Arial", "Arial Bold", 36)
        result = ensure_typography_consistency(typography, layout)
        self.assertEqual(result.font_size, 36)
        with self.assertWarns(Warning):
            ensure_typography_consistency(Typography("Courier New", 30, "#ffffff"), layout)

if __name__ == '__main__':
    unittest.main()
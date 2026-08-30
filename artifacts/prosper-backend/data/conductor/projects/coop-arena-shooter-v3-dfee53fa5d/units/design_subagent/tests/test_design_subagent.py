import unittest
from design_subagent import generate_color_palette, validate_hud_layout, ensure_typography_consistency
from design_subagent.models import ColorPalette, HUDLayout, Typography

class TestDesignSubagent(unittest.TestCase):

    def test_generate_color_palette_default(self):
        palette = generate_color_palette()
        self.assertEqual(palette.primary, "#123456")
        self.assertEqual(palette.secondary, "#789012")
        self.assertEqual(palette.background, "#FFFFFF")

    def test_validate_hud_layout_invalid_type(self):
        with self.assertRaises(ValueError):
            validate_hud_layout(HUDLayout("invalid", 14, 10))

    def test_ensure_typography_consistency_invalid_font_size(self):
        with self.assertRaises(ValueError):
            ensure_typography_consistency(Typography("Arial", 10, 14))

if __name__ == '__main__':
    unittest.main()
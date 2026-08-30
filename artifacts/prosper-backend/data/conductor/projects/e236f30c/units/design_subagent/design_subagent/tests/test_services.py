import unittest
from design_subagent.services import generate_color_palette, validate_hud_layout, ensure_typography_consistency
from design_subagent.models import HUDLayout, Typography

class TestDesignSubagentServices(unittest.TestCase):

    def test_generate_color_palette(self):
        palette = generate_color_palette()
        self.assertEqual(palette.primary, "#3498db")
        self.assertEqual(palette.secondary, "#2ecc71")
        self.assertEqual(palette.background, "#2f4f4f")

    def test_validate_hud_layout(self):
        layout = HUDLayout("fullscreen", 24, 10)
        self.assertTrue(validate_hud_layout(layout))
        with self.assertRaises(ValueError):
            validate_hud_layout(HUDLayout("invalid", 5, 1))

    def test_ensure_typography_consistency(self):
        typography = Typography("Arial", {"title": 36, "body": 18})
        self.assertTrue(ensure_typography_consistency(typography))
        with self.assertRaises(ValueError):
            ensure_typography_consistency(Typography("InvalidFont", {}))

if __name__ == '__main__':
    unittest.main()
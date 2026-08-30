import unittest
from design_subagent.services import generate_color_palette, layout_hud, select_typography
from design_subagent.models import ColorPalette, HUDLayout, Typography

class TestDesignSubagent(unittest.TestCase):

    def test_generate_color_palette(self):
        dark_palette = generate_color_palette("dark_mode")
        self.assertEqual(dark_palette.primary, "#333")
        self.assertEqual(dark_palette.secondary, "#666")
        self.assertEqual(dark_palette.background, "#000")
        
        light_palette = generate_color_palette("light_mode")
        self.assertEqual(light_palette.primary, "#FFF")
        self.assertEqual(light_palette.secondary, "#CCC")
        self.assertEqual(light_palette.background, "#FFF")

    def test_layout_hud(self):
        hard_layout = layout_hud("hard")
        self.assertEqual(hard_layout.layout_type, "compact")
        self.assertEqual(hard_layout.font_size, 12)
        self.assertEqual(hard_layout.padding, 4)
        
        easy_layout = layout_hud("easy")
        self.assertEqual(easy_layout.layout_type, "standard")
        self.assertEqual(easy_layout.font_size, 14)
        self.assertEqual(easy_layout.padding, 6)

    def test_select_typography(self):
        kids_typo = select_typography("kids")
        self.assertEqual(kids_typo.font_family, "Arial")
        self.assertEqual(kids_typo.font_size, 18)
        self.assertEqual(kids_typo.line_height, 1.5)
        
        adult_typo = select_typography("adults")
        self.assertEqual(adult_typo.font_family, "Calibri")
        self.assertEqual(adult_typo.font_size, 16)
        self.assertEqual(adult_typo.line_height, 1.2)

if __name__ == '__main__':
    unittest.main()
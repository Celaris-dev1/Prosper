import unittest
from design_subagent.services import DesignSubagentService
from design_subagent.models import Genre, ColorPalette

class TestDesignSubagentService(unittest.TestCase):

    def setUp(self):
        self.service = DesignSubagentService()

    def test_generate_color_palette_sci_fi(self):
        palette = self.service.generate_color_palette(Genre.SCIENCE_FICTION)
        self.assertEqual(palette.primary, "blue")
        self.assertEqual(palette.genre, Genre.SCIENCE_FICTION)

    def test_configure_hud_layout(self):
        palette = ColorPalette("test", "test", "test", Genre.SCIENCE_FICTION)
        hud = self.service.configure_hud_layout(palette, "custom")
        self.assertEqual(hud.layout_style, "custom")
        self.assertEqual(hud.color_scheme, palette)

    def test_select_typography_fantasy(self):
        typography = self.service.select_typography(Genre.FANTASY)
        self.assertEqual(typography.font_family, "Comic Sans")

if __name__ == '__main__':
    unittest.main()
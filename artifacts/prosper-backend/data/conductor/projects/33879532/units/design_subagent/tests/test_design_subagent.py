import unittest
from design_subagent import DesignSubagent, DesignSpec

class TestDesignSubagent(unittest.TestCase):
    def setUp(self):
        self.agent = DesignSubagent()

    def test_supported_genres(self):
        genres = self.agent.get_supported_genres()
        self.assertIn("arcade", genres)
        self.assertIn("puzzle", genres)

    def test_generate_design_arcade(self):
        spec = self.agent.generate_design("arcade")
        self.assertIsInstance(spec, DesignSpec)
        self.assertEqual(spec.genre, "arcade")
        self.assertEqual(spec.palette.primary, "#FF6B35")

    def test_generate_design_invalid_genre(self):
        with self.assertRaises(ValueError):
            self.agent.generate_design("unknown")

    def test_generate_design_empty_genre(self):
        with self.assertRaises(ValueError):
            self.agent.generate_design("")

    def test_generate_color_palette(self):
        palette = self.agent.generate_color_palette("puzzle")
        self.assertEqual(palette.primary, "#2D6A4F")

if __name__ == "__main__":
    unittest.main()
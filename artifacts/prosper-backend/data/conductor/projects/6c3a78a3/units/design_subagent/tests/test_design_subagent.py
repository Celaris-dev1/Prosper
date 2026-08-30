import unittest
from design_subagent import DesignSubagent, Palette, HUDLayout, Typography, AssetPrompt, DesignSpec


class TestDesignSubagent(unittest.TestCase):
    def setUp(self):
        self.agent = DesignSubagent()

    def test_supported_genres(self):
        self.assertIn("fantasy", self.agent.SUPPORTED_GENRES)
        self.assertIn("sci-fi", self.agent.SUPPORTED_GENRES)
        self.assertIn("horror", self.agent.SUPPORTED_GENRES)
        self.assertIn("casual", self.agent.SUPPORTED_GENRES)
        self.assertIn("pixel", self.agent.SUPPORTED_GENRES)
        self.assertIn("realistic", self.agent.SUPPORTED_GENRES)

    def test_get_palette(self):
        palette = self.agent.get_palette("fantasy")
        self.assertIsInstance(palette, Palette)
        self.assertEqual(palette.primary, "#7B2D8E")
        self.assertEqual(palette.background, "#1A0F2E")

    def test_get_layout(self):
        layout = self.agent.get_layout("sci-fi")
        self.assertIsInstance(layout, HUDLayout)
        self.assertEqual(layout.health_bar, (20, 20, 180, 18))

    def test_get_typography(self):
        typography = self.agent.get_typography("horror")
        self.assertIsInstance(typography, Typography)
        self.assertEqual(typography.font_family, "'Creepster', cursive")

    def test_get_asset_prompt(self):
        prompt = self.agent.get_asset_prompt("casual", "character")
        self.assertIsInstance(prompt, AssetPrompt)
        self.assertIn("friendly", prompt.prompt)

    def test_generate_spec(self):
        spec = self.agent.generate_spec("pixel")
        self.assertIsInstance(spec, DesignSpec)
        self.assertEqual(spec.genre, "pixel")
        self.assertIsInstance(spec.palette, Palette)
        self.assertIsInstance(spec.layout, HUDLayout)
        self.assertIsInstance(spec.typography, Typography)
        self.assertIn("character", spec.asset_prompts)

    def test_invalid_genre(self):
        with self.assertRaises(ValueError):
            self.agent.get_palette("unknown")

    def test_invalid_asset_type(self):
        with self.assertRaises(ValueError):
            self.agent.get_asset_prompt("fantasy", "weapon")

    def test_case_insensitive_genre(self):
        palette = self.agent.get_palette("FANTASY")
        self.assertEqual(palette.primary, "#7B2D8E")

    def test_to_dict(self):
        spec = self.agent.generate_spec("realistic")
        d = spec.to_dict()
        self.assertIn("palette", d)
        self.assertIn("layout", d)
        self.assertIn("typography", d)
        self.assertIn("asset_prompts", d)


if __name__ == "__main__":
    unittest.main()
import unittest

from design_subagent import (
    AssetPrompt,
    ColorPalette,
    DesignSpec,
    Genre,
    HUDLayout,
    Typography,
    DesignService,
    generate_asset_prompt,
    generate_design_spec,
)


class TestDesignSubagent(unittest.TestCase):
    def setUp(self):
        self.genre = Genre(name="Sci-Fi", description="Futuristic")
        self.layout = HUDLayout(grid_columns=16)
        self.typography = Typography(font_family="Roboto", font_size=14, line_height=1.5)
        self.palette = ColorPalette(
            primary="#00ff00", secondary="#0000ff", accent="#ff00ff", background="#000000"
        )

    def test_generate_design_spec(self):
        spec = generate_design_spec(self.genre, self.layout, self.typography, self.palette)
        self.assertIsInstance(spec, DesignSpec)
        self.assertEqual(spec.genre, self.genre)

    def test_generate_asset_prompt(self):
        spec = generate_design_spec(self.genre, self.layout, self.typography, self.palette)
        prompt = generate_asset_prompt(spec)
        self.assertIsInstance(prompt, AssetPrompt)
        self.assertIn("Sci-Fi", prompt.prompt)

    def test_design_service(self):
        service = DesignService()
        spec = service.create_design_spec(self.genre, self.layout, self.typography, self.palette)
        self.assertIsInstance(spec, DesignSpec)
        prompt = service.create_asset_prompt(spec)
        self.assertIsInstance(prompt, AssetPrompt)


if __name__ == "__main__":
    unittest.main()
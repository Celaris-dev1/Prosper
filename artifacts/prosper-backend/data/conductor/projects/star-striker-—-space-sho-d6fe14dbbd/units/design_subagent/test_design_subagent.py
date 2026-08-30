import unittest
from design_subagent import generate_design_spec, generate_asset_prompt, DesignSpec, ColorPalette

class TestDesignSubagent(unittest.TestCase):
    def test_generate_design_spec_space_shooter(self):
        spec = generate_design_spec("space shooter")
        self.assertIsInstance(spec, DesignSpec)
        self.assertEqual(spec.genre, "space shooter")
        self.assertIsInstance(spec.palette, ColorPalette)
        self.assertEqual(spec.palette.primary, "#00bfff")
        self.assertEqual(len(spec.asset_prompts), 3)

    def test_generate_design_spec_unknown_genre(self):
        spec = generate_design_spec("unknown")
        self.assertIsInstance(spec, DesignSpec)
        self.assertEqual(spec.genre, "unknown")
        self.assertEqual(len(spec.asset_prompts), 0)

    def test_generate_asset_prompt(self):
        prompt = generate_asset_prompt("spaceship", "space shooter")
        self.assertEqual(prompt.kind, "spaceship")
        self.assertIn("space shooter", prompt.prompt)

    def test_generate_asset_prompt_invalid(self):
        with self.assertRaises(ValueError):
            generate_asset_prompt("invalid", "space shooter")

if __name__ == "__main__":
    unittest.main()
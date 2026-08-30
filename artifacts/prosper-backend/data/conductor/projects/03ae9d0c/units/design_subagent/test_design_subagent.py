import unittest

from design_subagent import get_design_spec, DesignSpec


class TestDesignSubagent(unittest.TestCase):
    def test_get_design_spec_default(self):
        spec = get_design_spec()
        self.assertIsInstance(spec, DesignSpec)
        self.assertEqual(spec.genre, "desert_snake")
        self.assertEqual(spec.palette.background, "#f4a460")
        self.assertEqual(spec.hud.score_position, "top-left")
        self.assertEqual(spec.typography.font_family, "'Courier New', monospace")
        self.assertIn("desert", spec.asset_prompts.background.lower())

    def test_get_design_spec_invalid_genre(self):
        with self.assertRaises(ValueError):
            get_design_spec("space")


if __name__ == "__main__":
    unittest.main()
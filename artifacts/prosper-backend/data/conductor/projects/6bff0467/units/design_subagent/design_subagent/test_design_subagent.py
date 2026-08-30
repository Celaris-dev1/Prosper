import unittest

from design_subagent import get_default_design_spec, generate_asset_prompt, validate_design_spec, DesignSpec


class TestDesignSubagent(unittest.TestCase):
    def test_default_spec(self):
        spec = get_default_design_spec()
        self.assertIsInstance(spec, DesignSpec)
        self.assertTrue(validate_design_spec(spec))

    def test_generate_asset_prompt(self):
        prompt = generate_asset_prompt("player_ship")
        self.assertIn("spaceship", prompt)
        with self.assertRaises(ValueError):
            generate_asset_prompt("unknown")

    def test_validate_invalid_spec(self):
        spec = get_default_design_spec()
        spec.palette.primary = "not-a-color"
        self.assertFalse(validate_design_spec(spec))


if __name__ == "__main__":
    unittest.main()
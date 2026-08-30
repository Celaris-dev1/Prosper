import unittest

from design_subagent import DesignSubagent

class TestDesignSubagent(unittest.TestCase):
    def setUp(self):
        self.agent = DesignSubagent()

    def test_generate_design_valid_genre(self):
        for genre in self.agent.supported_genres:
            spec = self.agent.generate_design(genre, (800, 600))
            self.assertIn("palette", spec)
            self.assertIn("typography", spec)
            self.assertIn("hud_layout", spec)
            self.assertIn("asset_prompts", spec)
            self.assertEqual(len(spec["palette"]), 5)
            self.assertEqual(spec["screen_size"], [800, 600])

    def test_generate_design_invalid_genre(self):
        with self.assertRaises(ValueError):
            self.agent.generate_design("unknown", (800, 600))

    def test_generate_design_invalid_screen_size(self):
        with self.assertRaises(ValueError):
            self.agent.generate_design("fantasy", (0, 600))
        with self.assertRaises(ValueError):
            self.agent.generate_design("fantasy", (800, -1))
        with self.assertRaises(ValueError):
            self.agent.generate_design("fantasy", (800, 600, 1))

if __name__ == "__main__":
    unittest.main()
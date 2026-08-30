import unittest
from design_subagent import get_design_spec, get_all_design_specs, DesignServiceError, DesignSpec

class TestDesignService(unittest.TestCase):

    def test_get_design_spec_known_genre(self):
        spec = get_design_spec("fantasy")
        self.assertIsInstance(spec, DesignSpec)
        self.assertEqual(spec.genre, "fantasy")
        self.assertIsNotNone(spec.palette)
        self.assertIsNotNone(spec.hud)
        self.assertIsNotNone(spec.typography)
        self.assertIsNotNone(spec.asset_prompts)

    def test_get_design_spec_case_insensitive(self):
        spec = get_design_spec("SCI-FI")
        self.assertEqual(spec.genre, "sci-fi")

    def test_get_design_spec_invalid_genre(self):
        with self.assertRaises(DesignServiceError):
            get_design_spec("unknown")

    def test_get_design_spec_empty_string(self):
        with self.assertRaises(DesignServiceError):
            get_design_spec("")

    def test_get_all_design_specs(self):
        specs = get_all_design_specs()
        self.assertIn("fantasy", specs)
        self.assertIn("sci-fi", specs)
        self.assertIn("horror", specs)
        self.assertIn("casual", specs)

    def test_all_specs_have_required_fields(self):
        for genre, spec in get_all_design_specs().items():
            self.assertEqual(spec.genre, genre)
            self.assertTrue(spec.palette.primary)
            self.assertTrue(spec.palette.secondary)
            self.assertTrue(spec.palette.accent)
            self.assertTrue(spec.palette.background)
            self.assertTrue(spec.palette.text)
            self.assertTrue(spec.hud.health_bar_position)
            self.assertTrue(spec.hud.score_position)
            self.assertTrue(spec.hud.minimap_position)
            self.assertTrue(spec.hud.inventory_position)
            self.assertTrue(spec.typography.font_family)
            self.assertGreater(spec.typography.title_size, 0)
            self.assertGreater(spec.typography.body_size, 0)
            self.assertGreater(spec.typography.hud_size, 0)
            self.assertTrue(spec.asset_prompts.character)
            self.assertTrue(spec.asset_prompts.environment)
            self.assertTrue(spec.asset_prompts.ui)

if __name__ == "__main__":
    unittest.main()
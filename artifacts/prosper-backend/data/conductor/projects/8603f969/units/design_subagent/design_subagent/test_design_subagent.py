import unittest
from .models import DesignSpec
from .services import generate_design_spec

class TestDesignSubagent(unittest.TestCase):
    def test_generate_design_spec_fruit_catch(self):
        spec = generate_design_spec("fruit catch")
        self.assertIsInstance(spec, DesignSpec)
        self.assertEqual(spec.genre, "fruit catch")
        self.assertEqual(spec.palette.primary, "#FF6B35")
        self.assertEqual(spec.typography.heading_size, 48)
        self.assertEqual(spec.hud.score_position, "top-left")
        self.assertGreater(len(spec.asset_prompts), 0)

    def test_generate_design_spec_unknown_genre(self):
        spec = generate_design_spec("unknown")
        self.assertIsInstance(spec, DesignSpec)
        self.assertEqual(spec.palette.primary, "#333333")
        self.assertEqual(len(spec.asset_prompts), 0)

if __name__ == "__main__":
    unittest.main()
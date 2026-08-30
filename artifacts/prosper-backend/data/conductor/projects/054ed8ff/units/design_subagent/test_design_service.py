import unittest
from design_service import get_design_spec, validate_design_spec
from design_spec import DesignSpec

class TestDesignService(unittest.TestCase):
    def test_get_platformer_spec(self):
        spec = get_design_spec("platformer")
        self.assertIsInstance(spec, DesignSpec)
        self.assertEqual(spec.genre, "platformer")
        self.assertTrue(validate_design_spec(spec))

    def test_get_unsupported_genre(self):
        with self.assertRaises(ValueError):
            get_design_spec("rpg")

    def test_validate_invalid_spec(self):
        spec = get_design_spec("platformer")
        spec.palette.background = "not-a-color"
        self.assertFalse(validate_design_spec(spec))

if __name__ == "__main__":
    unittest.main()
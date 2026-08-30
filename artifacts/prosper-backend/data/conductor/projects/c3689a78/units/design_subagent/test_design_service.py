"""
Unit tests for the DesignSubagent service.
"""

import unittest
from design_service import DesignSubagent, generate_design_spec


class TestDesignSubagent(unittest.TestCase):
    """Test the design subagent functionality."""

    def setUp(self):
        self.agent = DesignSubagent()

    def test_generate_full_spec_keys(self):
        """Test that the full spec contains all required top-level keys."""
        spec = self.agent.generate_full_spec()
        self.assertIn("genre", spec)
        self.assertIn("palette", spec)
        self.assertIn("hud_layout", spec)
        self.assertIn("typography", spec)
        self.assertIn("asset_prompts", spec)

    def test_genre_validation(self):
        """Test that unsupported genres raise ValueError."""
        with self.assertRaises(ValueError):
            DesignSubagent("invalid_genre")

    def test_palette_has_expected_colors(self):
        """Test that palette contains core color roles."""
        palette = self.agent.generate_palette()
        required = ["primary", "secondary", "accent", "background"]
        for color in required:
            self.assertIn(color, palette)

    def test_hud_layout_has_elements(self):
        """Test that HUD layout contains at least health bar and score."""
        hud = self.agent.generate_hud_layout()
        self.assertIn("health_bar", hud)
        self.assertIn("score", hud)

    def test_typography_has_font_family(self):
        """Test that typography contains a font family."""
        typography = self.agent.generate_typography()
        self.assertIn("font_family", typography)

    def test_asset_prompts_not_empty(self):
        """Test that asset prompts list is non-empty."""
        prompts = self.agent.generate_asset_prompts()
        self.assertGreater(len(prompts), 0)

    def test_convenience_function(self):
        """Test the module-level generate_design_spec function."""
        spec = generate_design_spec()
        self.assertEqual(spec["genre"], "multiplayer_platformer")


if __name__ == "__main__":
    unittest.main()
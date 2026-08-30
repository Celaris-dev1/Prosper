import unittest
from design_subagent import generate_asset_prompt, validate_game_theme
from design_subagent.models import ColorPalette, HUDLayout, Typography

class TestDesignSubagent(unittest.TestCase):

    def test_generate_asset_prompt(self):
        self.assertEqual(generate_asset_prompt("summer"), "Create vibrant, sunny assets.")
        self.assertEqual(generate_asset_prompt("space"), "Design futuristic, galaxy-themed assets.")
        self.assertEqual(generate_asset_prompt("other"), "Create generic, colorful game assets.")

    def test_validate_game_theme(self):
        palette = ColorPalette("black", "white", "gray")
        layout = HUDLayout(20, 10, "vertical")
        typography = Typography("Sans", "black", False)
        
        self.assertTrue(validate_game_theme(palette, layout, typography))
        
        # Edge case
        palette.background = palette.primary
        self.assertFalse(validate_game_theme(palette, layout, typography))

if __name__ == '__main__':
    unittest.main()
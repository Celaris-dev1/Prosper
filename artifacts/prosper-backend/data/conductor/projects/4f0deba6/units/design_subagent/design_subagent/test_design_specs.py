import unittest
from design_subagent import DesignSubagent

class TestDesignSubagent(unittest.TestCase):
    def setUp(self):
        self.agent = DesignSubagent()

    def test_color_palette(self):
        palette = self.agent.get_color_palette()
        self.assertEqual(palette.background, "#87CEEB")
        self.assertEqual(palette.platform, "#8B4513")
        self.assertEqual(palette.player, "#FF4500")
        self.assertEqual(palette.coin, "#FFD700")
        self.assertEqual(palette.obstacle, "#FF0000")
        self.assertEqual(palette.ui_text, "#FFFFFF")
        self.assertEqual(palette.ui_background, "#000000")

    def test_hud_layout(self):
        hud = self.agent.get_hud_layout()
        self.assertEqual(hud.score_position, (10, 10))
        self.assertEqual(hud.lives_position, (10, 50))
        self.assertEqual(hud.timer_position, (10, 90))
        self.assertEqual(hud.font_size, 20)

    def test_typography(self):
        typo = self.agent.get_typography()
        self.assertEqual(typo.font_family, "Arial, sans-serif")
        self.assertEqual(typo.title_size, 48)
        self.assertEqual(typo.hud_size, 20)
        self.assertEqual(typo.message_size, 24)

    def test_asset_prompts(self):
        prompts = self.agent.get_asset_prompts()
        self.assertIn("player", prompts.__dict__)
        self.assertIn("coin", prompts.__dict__)
        self.assertIn("platform", prompts.__dict__)
        self.assertIn("obstacle", prompts.__dict__)
        self.assertIn("background", prompts.__dict__)

    def test_invalid_genre(self):
        with self.assertRaises(ValueError):
            DesignSubagent(genre="rpg")

if __name__ == "__main__":
    unittest.main()
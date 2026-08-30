import unittest

from design_subagent import DesignSubagent


class TestDesignSubagent(unittest.TestCase):
    def setUp(self):
        self.agent = DesignSubagent("fantasy")

    def test_known_genre_palette(self):
        palette = self.agent.get_palette()
        self.assertIn("primary", palette)
        self.assertIn("secondary", palette)
        self.assertIn("accent", palette)
        self.assertIn("background", palette)
        self.assertIn("text", palette)

    def test_known_genre_hud(self):
        hud = self.agent.get_hud_layout()
        self.assertIn("health_bar", hud)
        self.assertIn("mana_bar", hud)
        self.assertIn("minimap", hud)
        self.assertIn("inventory", hud)
        self.assertIn("quest_log", hud)

    def test_known_genre_typography(self):
        typo = self.agent.get_typography()
        self.assertIn("font_family", typo)
        self.assertIn("base_size", typo)
        self.assertIn("heading_size", typo)
        self.assertIn("weights", typo)

    def test_known_genre_asset_prompts(self):
        prompts = self.agent.get_asset_prompts()
        self.assertIn("character", prompts)
        self.assertIn("tileset", prompts)
        self.assertIn("ui", prompts)
        self.assertIn("environment", prompts)

    def test_unknown_genre_falls_back(self):
        agent = DesignSubagent("nonexistent")
        self.assertEqual(agent.get_palette(), DesignSubagent("fantasy").get_palette())

    def test_empty_genre_falls_back(self):
        agent = DesignSubagent("")
        self.assertEqual(agent.get_palette(), DesignSubagent("fantasy").get_palette())

    def test_set_genre(self):
        self.agent.set_genre("sci-fi")
        self.assertEqual(self.agent.get_palette()["primary"], "#00b4d8")

    def test_get_all(self):
        all_data = self.agent.get_all()
        self.assertEqual(all_data["genre"], "fantasy")
        self.assertIn("palette", all_data)
        self.assertIn("hud", all_data)
        self.assertIn("typography", all_data)
        self.assertIn("asset_prompts", all_data)

    def test_list_genres(self):
        genres = DesignSubagent.list_genres()
        self.assertIn("fantasy", genres)
        self.assertIn("sci-fi", genres)
        self.assertIn("horror", genres)


if __name__ == "__main__":
    unittest.main()
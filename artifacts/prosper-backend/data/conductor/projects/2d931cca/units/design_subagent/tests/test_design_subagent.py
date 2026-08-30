import unittest
from design_subagent.services import generate_design_docs, suggest_balance_tweaks, validate_design_consistency
from design_subagent.models import DesignDocument, BalanceSuggestion

class TestDesignSubagent(unittest.TestCase):

    def test_generate_design_docs(self):
        game_params = {"title": "Test Game", "genre": "Space Shooter"}
        doc = generate_design_docs(game_params)
        self.assertIsInstance(doc, DesignDocument)
        self.assertEqual(doc.title, "Test Game")

    def test_suggest_balance_tweaks(self):
        gameplay_data = [{"player_score": 100, "enemy_score": 200}, {"player_score": 300, "enemy_score": 100}]
        tweaks = suggest_balance_tweaks(gameplay_data)
        self.assertIsInstance(tweaks, list)
        self.assertIsInstance(tweaks[0], BalanceSuggestion)
        self.assertEqual(tweaks[0].tweak, "Increase Player Power")

    def test_validate_design_consistency(self):
        doc = DesignDocument(title="Consistent Doc", content="This doc is consistent")
        self.assertTrue(validate_design_consistency(doc))
        doc = DesignDocument(title="", content="Empty title")
        self.assertFalse(validate_design_consistency(doc))

if __name__ == '__main__':
    unittest.main()
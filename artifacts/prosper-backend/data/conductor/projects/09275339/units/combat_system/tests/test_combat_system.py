import unittest
from combat_system import API, CombatModel, CombatService

class TestCombatSystem(unittest.TestCase):
    def test_api_init(self):
        api = API()
        self.assertIsInstance(api, API)
    def test_combat_model_init(self):
        model = CombatModel()
        self.assertIsInstance(model, CombatModel)
    def test_combat_service_init(self):
        service = CombatService()
        self.assertIsInstance(service, CombatService)

if __name__ == '__main__':
    unittest.main()
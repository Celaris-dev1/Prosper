import unittest
from design_subagent.services import DesignService

class TestDesignSubagent(unittest.TestCase):

    def test_sci_fi_design(self):
        service = DesignService("sci-fi")
        design = service.get_design_elements()
        self.assertEqual(design["color_palette"], ["#FF69B4", "#33CC33", "#6666FF"])
        self.assertEqual(design["hud_layout"], "fullscreen")
        self.assertEqual(design["typography"], "Arial")
        self.assertEqual(design["asset_prompt"], "Generate a futuristic cityscape.")

    def test_fantasy_design(self):
        service = DesignService("fantasy")
        design = service.get_design_elements()
        self.assertEqual(design["color_palette"], ["#FFD700", "#008000", "#800080"])
        self.assertEqual(design["hud_layout"], "windowed")
        self.assertEqual(design["typography"], "Times New Roman")
        self.assertEqual(design["asset_prompt"], "Generate a medieval castle.")

    def test_default_design(self):
        service = DesignService("unknown")
        design = service.get_design_elements()
        self.assertEqual(design["color_palette"], ["#FFFFFF", "#000000", "#808080"])
        self.assertEqual(design["hud_layout"], "fullscreen")
        self.assertEqual(design["typography"], "Arial")
        self.assertEqual(design["asset_prompt"], "Generate a generic landscape.")

if __name__ == '__main__':
    unittest.main()
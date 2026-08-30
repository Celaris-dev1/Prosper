import unittest
from design_subagent.services import DesignSubagent, generate_design_document, validate_design_consistency
from design_subagent.models import DesignDocument, DesignValidationReport
import os
import yaml

class TestDesignSubagent(unittest.TestCase):

    def test_generate_design_document(self):
        design_data = {"test": "data"}
        doc = generate_design_document(design_data)
        self.assertIsInstance(doc, DesignDocument)
        self.assertEqual(doc.data, design_data)

    def test_validate_design_consistency_missing_field(self):
        doc = DesignDocument({})
        report = validate_design_consistency(doc)
        self.assertIsInstance(report, DesignValidationReport)
        self.assertEqual(len(report.errors), 1)
        self.assertIn("Missing required_field", report.errors[0])

    def test_config_load(self):
        # Assuming a test config file exists in the test directory
        test_config_path = os.path.join(os.path.dirname(__file__), "test_config.yaml")
        agent = DesignSubagent(test_config_path)
        self.assertIsInstance(agent.config, dict)
        # Basic check; actual content validation depends on expected config structure
        self.assertTrue(agent.config)

if __name__ == '__main__':
    unittest.main()
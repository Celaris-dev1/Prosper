import unittest
from unittest.mock import Mock
import yaml
from pathlib import Path
from contracts import openapi  # Assuming the openapi.yaml is loaded into a Python module 'contracts.openapi'

class TestOpenAPI(unittest.TestCase):

    def test_load_openapi(self):
        # Simple test to ensure the YAML can be loaded without errors
        with open('openapi.yaml', 'r') as file:
            try:
                yaml.safe_load(file)
            except yaml.YAMLError as e:
                self.fail(f"Failed to load openapi.yaml: {e}")

    def test_security_scheme(self):
        # Mock test for security scheme presence
        with open('openapi.yaml', 'r') as file:
            data = yaml.safe_load(file)
            self.assertIn('components', data)
            self.assertIn('securitySchemes', data['components'])
            self.assertIn('bearerAuth', data['components']['securitySchemes'])

if __name__ == '__main__':
    unittest.main()
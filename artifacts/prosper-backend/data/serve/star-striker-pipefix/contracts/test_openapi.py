import unittest
from pathlib import Path
import yaml

class TestOpenAPI(unittest.TestCase):

    def test_openapi_yaml(self):
        openapi_path = Path("openapi.yaml")
        with openapi_path.open('r') as file:
            try:
                yaml.safe_load(file)
            except yaml.YAMLError as exc:
                self.fail(f"OpenAPI YAML failed validation: {exc}")

if __name__ == '__main__':
    unittest.main()
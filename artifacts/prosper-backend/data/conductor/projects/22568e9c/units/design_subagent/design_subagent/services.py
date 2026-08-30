import os
from typing import Dict
import yaml
from .models import DesignDocument, DesignValidationReport

class DesignSubagent:
    def __init__(self, config_path: str):
        self.config = self.load_config(config_path)

    @staticmethod
    def load_config(path: str) -> Dict:
        with open(path, 'r') as file:
            return yaml.safe_load(file)

    def generate_design_document(self, design_data: Dict) -> DesignDocument:
        # Simplified example; actual implementation may involve more complex logic
        return DesignDocument(design_data)

    def validate_design_consistency(self, design_doc: DesignDocument) -> DesignValidationReport:
        # Basic validation example
        report = DesignValidationReport()
        if not design_doc.data.get("required_field"):
            report.errors.append("Missing required_field")
        return report

def generate_design_document(design_data: Dict) -> DesignDocument:
    agent = DesignSubagent(os.path.join(os.getcwd(), "config.yaml"))
    return agent.generate_design_document(design_data)

def validate_design_consistency(design_doc: DesignDocument) -> DesignValidationReport:
    agent = DesignSubagent(os.path.join(os.getcwd(), "config.yaml"))
    return agent.validate_design_consistency(design_doc)
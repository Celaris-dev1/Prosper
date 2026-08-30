from dataclasses import dataclass
from typing import List

@dataclass
class DesignDocument:
    data: Dict

@dataclass
class DesignValidationReport:
    errors: List[str] = None

    def __post_init__(self):
        if self.errors is None:
            self.errors = []
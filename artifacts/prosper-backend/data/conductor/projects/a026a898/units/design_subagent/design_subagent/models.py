from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional
from enum import Enum

class RuleType(Enum):
    SCENE_KEY = "scene_key"
    ASSET_EXISTENCE = "asset_existence"
    NAMING_CONVENTION = "naming_convention"
    EDGE_CASE = "edge_case"

class Severity(Enum):
    ERROR = "error"
    WARNING = "warning"
    INFO = "info"

@dataclass
class ValidationRule:
    id: str
    rule_type: RuleType
    description: str
    pattern: Optional[str] = None
    required_assets: List[str] = field(default_factory=list)
    severity: Severity = Severity.ERROR

@dataclass
class ValidationIssue:
    rule_id: str
    message: str
    severity: Severity
    context: Dict[str, Any] = field(default_factory=dict)

@dataclass
class ValidationResult:
    is_valid: bool
    issues: List[ValidationIssue] = field(default_factory=list)
    checked_rules: List[str] = field(default_factory=list)

@dataclass
class DesignReport:
    project_title: str
    validation_results: List[ValidationResult]
    summary: Dict[str, int] = field(default_factory=dict)
    placeholders_generated: List[str] = field(default_factory=list)
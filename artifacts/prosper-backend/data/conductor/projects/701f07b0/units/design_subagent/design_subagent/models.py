from typing import Dict, List, Optional, Any
from pydantic import BaseModel, Field, validator
from enum import Enum

class RuleType(str, Enum):
    MECHANIC = "mechanic"
    BALANCE = "balance"
    AESTHETIC = "aesthetic"
    DEPENDENCY = "dependency"

class Severity(str, Enum):
    ERROR = "error"
    WARNING = "warning"
    INFO = "info"

class DesignRule(BaseModel):
    id: str
    type: RuleType
    description: str
    severity: Severity
    condition: str  # Python expression to evaluate
    message: str
    dependencies: List[str] = Field(default_factory=list)

    @validator("condition")
    def validate_condition(cls, v):
        if not v.strip():
            raise ValueError("Condition cannot be empty")
        return v

class BalanceConfig(BaseModel):
    player_health: int
    player_damage: int
    enemy_health: Dict[str, int]
    enemy_damage: Dict[str, int]
    pickup_spawn_rate: float
    wave_difficulty_scaling: float
    boss_health: int
    boss_damage: int

class ValidationIssue(BaseModel):
    rule_id: str
    rule_type: RuleType
    severity: Severity
    message: str
    context: Dict[str, Any] = Field(default_factory=dict)

class ValidationReport(BaseModel):
    is_valid: bool
    issues: List[ValidationIssue] = Field(default_factory=list)
    balance_issues: List[ValidationIssue] = Field(default_factory=list)
    missing_assets: List[str] = Field(default_factory=list)
    unreachable_states: List[str] = Field(default_factory=list)

    def add_issue(self, issue: ValidationIssue):
        self.issues.append(issue)
        if issue.severity == Severity.ERROR:
            self.is_valid = False

    def add_balance_issue(self, issue: ValidationIssue):
        self.balance_issues.append(issue)
        if issue.severity == Severity.ERROR:
            self.is_valid = False
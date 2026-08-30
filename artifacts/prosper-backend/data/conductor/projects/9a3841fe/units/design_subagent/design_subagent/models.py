from typing import List, Dict, Optional, Any
from pydantic import BaseModel, Field
from datetime import datetime
from enum import Enum

class SystemType(str, Enum):
    MECHANICS = "mechanics"
    UI_UX = "ui_ux"
    PROGRESSION = "progression"
    AUDIO = "audio"
    PHYSICS = "physics"

class Severity(str, Enum):
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"

class ValidationIssue(BaseModel):
    system: SystemType
    description: str
    severity: Severity
    suggested_fix: Optional[str] = None
    affected_components: List[str] = Field(default_factory=list)

class ValidationResult(BaseModel):
    is_valid: bool
    issues: List[ValidationIssue] = Field(default_factory=list)
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    checked_systems: List[SystemType] = Field(default_factory=list)

class ChangeRequest(BaseModel):
    id: str
    title: str
    description: str
    priority: Severity
    affected_systems: List[SystemType]
    dependencies: List[str] = Field(default_factory=list)
    status: str = "pending"
    created_at: datetime = Field(default_factory=datetime.utcnow)

class SystemSpec(BaseModel):
    name: str
    type: SystemType
    description: str
    dependencies: List[str] = Field(default_factory=list)
    config: Dict[str, Any] = Field(default_factory=dict)

class DesignDocument(BaseModel):
    version: str
    title: str
    systems: List[SystemSpec] = Field(default_factory=list)
    global_constraints: Dict[str, Any] = Field(default_factory=dict)
    last_updated: datetime = Field(default_factory=datetime.utcnow)
    metadata: Dict[str, Any] = Field(default_factory=dict)
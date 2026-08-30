from dataclasses import dataclass, field
from typing import Dict, List, Optional, Set

@dataclass
class DependencyNode:
    """Represents a system or component in the dependency graph."""
    id: str
    name: str
    dependencies: Set[str] = field(default_factory=set)
    dependents: Set[str] = field(default_factory=set)
    is_initialized: bool = False
    errors: List[str] = field(default_factory=list)

@dataclass
class WorkflowResult:
    """Result of an end-to-end workflow test."""
    workflow_name: str
    passed: bool
    errors: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)
    metrics: Dict[str, float] = field(default_factory=dict)
    system_states: Dict[str, Dict] = field(default_factory=dict)
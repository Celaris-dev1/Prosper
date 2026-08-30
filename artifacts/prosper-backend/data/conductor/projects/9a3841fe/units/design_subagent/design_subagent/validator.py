from typing import List, Dict, Optional
from design_subagent.models import (
    DesignDocument,
    ValidationResult,
    ValidationIssue,
    SystemType,
    Severity,
)

class DesignValidator:
    """Validates game systems against the design document."""

    def __init__(self, design_doc: DesignDocument):
        self.design_doc = design_doc
        self._system_name_map: Dict[str, SystemType] = {
            "mechanics": SystemType.MECHANICS,
            "ui_ux": SystemType.UI_UX,
            "progression": SystemType.PROGRESSION,
            "audio": SystemType.AUDIO,
            "physics": SystemType.PHYSICS,
        }

    def validate_all(self) -> ValidationResult:
        """Run all validation checks and return combined result."""
        results = []
        checked_systems = []

        for system in self.design_doc.systems:
            system_type = self._system_name_map.get(system.name.lower(), SystemType.MECHANICS)
            checked_systems.append(system_type)
            results.extend(self._validate_system(system, system_type))

        # Check global constraints
        results.extend(self._validate_global_constraints())

        # Check cross-system dependencies
        results.extend(self._validate_dependencies())

        is_valid = len(results) == 0
        return ValidationResult(
            is_valid=is_valid,
            issues=results,
            checked_systems=list(set(checked_systems)),
        )

    def _validate_system(self, system: SystemSpec, system_type: SystemType) -> List[ValidationIssue]:
        """Validate a single system against design rules."""
        issues = []

        # Rule: Every system must have a non-empty description
        if not system.description.strip():
            issues.append(
                ValidationIssue(
                    system=system_type,
                    description=f"System '{system.name}' has no description",
                    severity=Severity.HIGH,
                    suggested_fix="Add a descriptive paragraph for the system",
                    affected_components=[system.name],
                )
            )

        # Rule: Mechanics must define movement and collision rules
        if system_type == SystemType.MECHANICS:
            required_keys = {"movement", "collision", "interactions"}
            missing = required_keys - set(system.config.keys())
            if missing:
                issues.append(
                    ValidationIssue(
                        system=system_type,
                        description=f"Mechanics system missing required config keys: {missing}",
                        severity=Severity.CRITICAL,
                        suggested_fix=f"Add config entries for: {', '.join(missing)}",
                        affected_components=[system.name],
                    )
                )

        # Rule: UI/UX must define input mappings
        if system_type == SystemType.UI_UX:
            if "input_mappings" not in system.config:
                issues.append(
                    ValidationIssue(
                        system=system_type,
                        description="UI/UX system missing input_mappings in config",
                        severity=Severity.HIGH,
                        suggested_fix="Define input_mappings with all player actions",
                        affected_components=[system.name],
                    )
                )

        # Rule: Progression must define scoring and checkpoints
        if system_type == SystemType.PROGRESSION:
            required_keys = {"scoring", "checkpoints", "levels"}
            missing = required_keys - set(system.config.keys())
            if missing:
                issues.append(
                    ValidationIssue(
                        system=system_type,
                        description=f"Progression system missing required config keys: {missing}",
                        severity=Severity.CRITICAL,
                        suggested_fix=f"Add config entries for: {', '.join(missing)}",
                        affected_components=[system.name],
                    )
                )

        return issues

    def _validate_global_constraints(self) -> List[ValidationIssue]:
        """Validate global constraints from design document."""
        issues = []
        constraints = self.design_doc.global_constraints

        # Rule: Must have performance constraints
        if "performance" not in constraints:
            issues.append(
                ValidationIssue(
                    system=SystemType.MECHANICS,
                    description="Missing global performance constraints",
                    severity=Severity.MEDIUM,
                    suggested_fix="Add performance constraints (e.g., max FPS, physics steps)",
                    affected_components=["global"],
                )
            )

        # Rule: Must have input constraints
        if "input" not in constraints:
            issues.append(
                ValidationIssue(
                    system=SystemType.UI_UX,
                    description="Missing global input constraints",
                    severity=Severity.MEDIUM,
                    suggested_fix="Add input constraints (e.g., supported devices, rebinding)",
                    affected_components=["global"],
                )
            )

        return issues

    def _validate_dependencies(self) -> List[ValidationIssue]:
        """Check for circular dependencies and missing dependencies."""
        issues = []
        system_names = {s.name for s in self.design_doc.systems}

        for system in self.design_doc.systems:
            for dep in system.dependencies:
                if dep not in system_names:
                    issues.append(
                        ValidationIssue(
                            system=self._system_name_map.get(system.name.lower(), SystemType.MECHANICS),
                            description=f"System '{system.name}' depends on non-existent system '{dep}'",
                            severity=Severity.CRITICAL,
                            suggested_fix=f"Either add system '{dep}' or remove the dependency",
                            affected_components=[system.name, dep],
                        )
                    )

        # Check for circular dependencies (simple BFS check)
        if self._has_circular_dependencies():
            issues.append(
                ValidationIssue(
                    system=SystemType.MECHANICS,
                    description="Circular dependencies detected between systems",
                    severity=Severity.CRITICAL,
                    suggested_fix="Restructure system dependencies to remove cycles",
                    affected_components=list(system_names),
                )
            )

        return issues

    def _has_circular_dependencies(self) -> bool:
        """Detect circular dependencies using DFS."""
        graph = {s.name: s.dependencies for s in self.design_doc.systems}
        visited = set()
        recursion_stack = set()

        def dfs(node):
            visited.add(node)
            recursion_stack.add(node)
            for neighbor in graph.get(node, []):
                if neighbor not in visited:
                    if dfs(neighbor):
                        return True
                elif neighbor in recursion_stack:
                    return True
            recursion_stack.remove(node)
            return False

        for node in graph:
            if node not in visited:
                if dfs(node):
                    return True
        return False
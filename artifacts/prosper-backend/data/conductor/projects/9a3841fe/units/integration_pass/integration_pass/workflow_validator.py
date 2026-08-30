from typing import Dict, List, Optional, Any
from dataclasses import dataclass, field
import json

@dataclass
class WorkflowStep:
    system: str
    action: str
    expected_state: Dict[str, Any] = field(default_factory=dict)
    dependencies: List[str] = field(default_factory=list)

@dataclass
class WorkflowValidationResult:
    passed: bool
    step: str
    message: str
    details: Dict[str, Any] = field(default_factory=dict)

class WorkflowValidator:
    """Validates end-to-end workflows across game systems."""

    def __init__(self, dependency_graph: Optional['DependencyGraph'] = None):
        self.dependency_graph = dependency_graph
        self.workflows: Dict[str, List[WorkflowStep]] = {}
        self.results: List[WorkflowValidationResult] = []

    def add_workflow(self, name: str, steps: List[WorkflowStep]) -> None:
        """Register a workflow with its steps."""
        self.workflows[name] = steps

    def validate_workflow(self, name: str, initial_state: Dict[str, Any]) -> List[WorkflowValidationResult]:
        """Validate a workflow against the current system state."""
        if name not in self.workflows:
            raise ValueError(f"Workflow '{name}' not found")

        results = []
        current_state = initial_state.copy()

        for step in self.workflows[name]:
            # Check dependencies
            if self.dependency_graph:
                for dep in step.dependencies:
                    if dep not in current_state:
                        results.append(WorkflowValidationResult(
                            passed=False,
                            step=f"{step.system}.{step.action}",
                            message=f"Missing dependency: {dep}",
                            details={"expected": dep, "current_state": current_state}
                        ))
                        return results

            # Simulate action (in real usage, this would call the actual system)
            try:
                # This is a placeholder for actual system calls
                new_state = self._simulate_action(step, current_state)
                current_state.update(new_state)

                # Validate expected state
                for key, expected_value in step.expected_state.items():
                    if current_state.get(key) != expected_value:
                        results.append(WorkflowValidationResult(
                            passed=False,
                            step=f"{step.system}.{step.action}",
                            message=f"State mismatch for {key}",
                            details={
                                "expected": expected_value,
                                "actual": current_state.get(key)
                            }
                        ))
                        return results

                results.append(WorkflowValidationResult(
                    passed=True,
                    step=f"{step.system}.{step.action}",
                    message="Step validated successfully",
                    details={"state": current_state}
                ))

            except Exception as e:
                results.append(WorkflowValidationResult(
                    passed=False,
                    step=f"{step.system}.{step.action}",
                    message=str(e),
                    details={"error": str(e), "state": current_state}
                ))
                return results

        self.results.extend(results)
        return results

    def _simulate_action(self, step: WorkflowStep, state: Dict[str, Any]) -> Dict[str, Any]:
        """Simulate a system action (placeholder for actual implementation)."""
        # In a real implementation, this would call the actual system methods
        # For now, we'll just return a mock state change
        return {
            f"{step.system}_last_action": step.action,
            f"{step.system}_state": "updated"
        }

    def get_validation_report(self) -> Dict[str, Any]:
        """Generate a summary report of all validation results."""
        total = len(self.results)
        passed = sum(1 for r in self.results if r.passed)
        failed = total - passed

        return {
            "total_tests": total,
            "passed": passed,
            "failed": failed,
            "pass_rate": (passed / total * 100) if total > 0 else 0,
            "details": [
                {
                    "step": r.step,
                    "passed": r.passed,
                    "message": r.message,
                    "details": r.details
                }
                for r in self.results
            ]
        }

    def save_report(self, filepath: str) -> None:
        """Save the validation report to a JSON file."""
        with open(filepath, 'w') as f:
            json.dump(self.get_validation_report(), f, indent=2)
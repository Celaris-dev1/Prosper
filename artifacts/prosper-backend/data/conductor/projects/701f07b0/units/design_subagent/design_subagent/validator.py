import ast
import importlib.util
import sys
from pathlib import Path
from typing import Dict, Any, List, Optional
from .models import DesignRule, ValidationIssue, ValidationReport, Severity, RuleType

class DesignValidator:
    def __init__(self, rules_path: str = "design_subagent/design_rules.json"):
        self.rules_path = Path(rules_path)
        self.rules: List[DesignRule] = []
        self._load_rules()

    def _load_rules(self) -> None:
        """Load design rules from JSON file."""
        try:
            import json
            with open(self.rules_path, "r") as f:
                rules_data = json.load(f)
                self.rules = [DesignRule(**rule) for rule in rules_data]
        except FileNotFoundError:
            raise FileNotFoundError(f"Design rules file not found at {self.rules_path}")
        except json.JSONDecodeError as e:
            raise ValueError(f"Invalid JSON in design rules file: {e}")

    def _evaluate_condition(self, condition: str, context: Dict[str, Any]) -> bool:
        """Safely evaluate a condition string in the given context."""
        try:
            # Create a safe evaluation environment
            safe_dict = {
                "__builtins__": {},
                **context
            }
            # Parse the condition to AST and validate it's safe
            node = ast.parse(condition, mode="eval")
            if not self._is_safe_ast(node):
                raise ValueError("Unsafe condition expression")

            # Compile and evaluate
            code = compile(node, "<string>", "eval")
            return eval(code, safe_dict, {})
        except Exception as e:
            raise ValueError(f"Error evaluating condition '{condition}': {e}")

    def _is_safe_ast(self, node: ast.AST) -> bool:
        """Check if AST node is safe to evaluate (no function calls, imports, etc.)."""
        if isinstance(node, ast.Expression):
            return self._is_safe_ast(node.body)
        elif isinstance(node, ast.BoolOp):
            return all(self._is_safe_ast(value) for value in node.values)
        elif isinstance(node, ast.BinOp):
            return self._is_safe_ast(node.left) and self._is_safe_ast(node.right)
        elif isinstance(node, ast.UnaryOp):
            return self._is_safe_ast(node.operand)
        elif isinstance(node, ast.Compare):
            return all(
                self._is_safe_ast(comparator) for comparator in node.comparators
            ) and self._is_safe_ast(node.left)
        elif isinstance(node, ast.Name):
            return True  # Variable access is allowed
        elif isinstance(node, (ast.Num, ast.Str, ast.NameConstant, ast.Constant)):
            return True  # Literals are safe
        elif isinstance(node, ast.List):
            return all(self._is_safe_ast(elt) for elt in node.elts)
        elif isinstance(node, ast.Dict):
            return all(
                self._is_safe_ast(k) and self._is_safe_ast(v)
                for k, v in zip(node.keys, node.values)
            )
        elif isinstance(node, ast.Tuple):
            return all(self._is_safe_ast(elt) for elt in node.elts)
        return False

    def validate_system(
        self,
        system_name: str,
        context: Dict[str, Any],
        dependencies: Optional[List[str]] = None
    ) -> ValidationReport:
        """
        Validate a system against all design rules.

        Args:
            system_name: Name of the system being validated
            context: Dictionary of variables available for condition evaluation
            dependencies: List of dependencies to check

        Returns:
            ValidationReport with all issues found
        """
        report = ValidationReport(is_valid=True)
        dependencies = dependencies or []

        for rule in self.rules:
            # Check dependency requirements
            if rule.dependencies and not all(dep in dependencies for dep in rule.dependencies):
                report.add_issue(ValidationIssue(
                    rule_id=rule.id,
                    rule_type=rule.type,
                    severity=Severity.ERROR,
                    message=f"Missing dependencies for rule {rule.id}: {rule.dependencies}",
                    context={"system": system_name}
                ))
                continue

            # Evaluate the rule condition
            try:
                condition_result = self._evaluate_condition(rule.condition, {
                    **context,
                    "system": system_name
                })

                if not condition_result:
                    report.add_issue(ValidationIssue(
                        rule_id=rule.id,
                        rule_type=rule.type,
                        severity=rule.severity,
                        message=rule.message,
                        context={"system": system_name}
                    ))
            except Exception as e:
                report.add_issue(ValidationIssue(
                    rule_id=rule.id,
                    rule_type=rule.type,
                    severity=Severity.ERROR,
                    message=f"Rule evaluation failed: {str(e)}",
                    context={"system": system_name}
                ))

        return report

    def check_missing_assets(self, required_assets: List[str], available_assets: List[str]) -> List[str]:
        """Check for missing assets."""
        return [asset for asset in required_assets if asset not in available_assets]

    def check_unreachable_states(self, state_graph: Dict[str, List[str]], start_state: str) -> List[str]:
        """
        Check for unreachable states in a state graph.

        Args:
            state_graph: Dictionary mapping states to their transitions
            start_state: The initial state

        Returns:
            List of unreachable states
        """
        visited = set()
        stack = [start_state]

        while stack:
            state = stack.pop()
            if state in visited:
                continue
            visited.add(state)
            for next_state in state_graph.get(state, []):
                if next_state not in visited:
                    stack.append(next_state)

        all_states = set(state_graph.keys())
        for transitions in state_graph.values():
            all_states.update(transitions)

        return list(all_states - visited)
import json
import re
from pathlib import Path
from typing import Dict, List, Optional
from .models import (
    ValidationRule,
    ValidationResult,
    ValidationIssue,
    RuleType,
    Severity,
)

class DesignValidator:
    def __init__(self, rules_config_path: str):
        self.rules: List[ValidationRule] = self._load_rules(rules_config_path)
        self._scene_keys: Optional[List[str]] = None

    def _load_rules(self, config_path: str) -> List[ValidationRule]:
        """Load validation rules from JSON config."""
        try:
            with open(config_path, "r") as f:
                config = json.load(f)
            rules = []
            for rule_data in config.get("rules", []):
                rule = ValidationRule(
                    id=rule_data["id"],
                    rule_type=RuleType(rule_data["rule_type"]),
                    description=rule_data["description"],
                    pattern=rule_data.get("pattern"),
                    required_assets=rule_data.get("required_assets", []),
                    severity=Severity(rule_data.get("severity", "error")),
                )
                rules.append(rule)
            return rules
        except (FileNotFoundError, json.JSONDecodeError, KeyError) as e:
            raise ValueError(f"Failed to load rules from {config_path}: {e}")

    def set_scene_keys(self, scene_keys: List[str]) -> None:
        """Set the list of scene keys to validate against."""
        self._scene_keys = scene_keys

    def _check_scene_key_rule(
        self, rule: ValidationRule, scenes: List[str]
    ) -> List[ValidationIssue]:
        """Check if required scene keys exist."""
        issues = []
        if self._scene_keys is None:
            return issues

        for required_key in rule.required_assets:
            if required_key not in self._scene_keys:
                issues.append(
                    ValidationIssue(
                        rule_id=rule.id,
                        message=f"Missing required scene key: {required_key}",
                        severity=rule.severity,
                        context={"required_key": required_key, "available_keys": self._scene_keys},
                    )
                )
        return issues

    def _check_naming_rule(
        self, rule: ValidationRule, scenes: List[str]
    ) -> List[ValidationIssue]:
        """Check naming conventions using regex patterns."""
        issues = []
        if rule.pattern is None:
            return issues

        pattern = re.compile(rule.pattern)
        for scene in scenes:
            if not pattern.match(scene):
                issues.append(
                    ValidationIssue(
                        rule_id=rule.id,
                        message=f"Scene '{scene}' does not match naming pattern: {rule.pattern}",
                        severity=rule.severity,
                        context={"scene": scene, "pattern": rule.pattern},
                    )
                )
        return issues

    def validate_scenes(self, scenes: List[str]) -> ValidationResult:
        """Validate a list of scene keys against all rules."""
        issues: List[ValidationIssue] = []
        checked_rules: List[str] = []

        for rule in self.rules:
            checked_rules.append(rule.id)
            if rule.rule_type == RuleType.SCENE_KEY:
                issues.extend(self._check_scene_key_rule(rule, scenes))
            elif rule.rule_type == RuleType.NAMING_CONVENTION:
                issues.extend(self._check_naming_rule(rule, scenes))

        return ValidationResult(
            is_valid=len(issues) == 0,
            issues=issues,
            checked_rules=checked_rules,
        )

    def validate_assets(self, assets: List[str]) -> ValidationResult:
        """Validate asset existence against rules."""
        issues: List[ValidationIssue] = []
        checked_rules: List[str] = []

        for rule in self.rules:
            if rule.rule_type != RuleType.ASSET_EXISTENCE:
                continue
            checked_rules.append(rule.id)
            for required_asset in rule.required_assets:
                if required_asset not in assets:
                    issues.append(
                        ValidationIssue(
                            rule_id=rule.id,
                            message=f"Missing required asset: {required_asset}",
                            severity=rule.severity,
                            context={"required_asset": required_asset, "available_assets": assets},
                        )
                    )

        return ValidationResult(
            is_valid=len(issues) == 0,
            issues=issues,
            checked_rules=checked_rules,
        )
"""Build Quality Test (CC2-6) - Validates generated game builds"""
import re
from pathlib import Path
from typing import Any, Dict, List, Tuple
import yaml


class BuildQualityReport:
    """Report on build quality test results"""
    
    def __init__(self):
        self.passed = True
        self.checks: List[Dict[str, Any]] = []
        self.warnings: List[str] = []
        self.errors: List[str] = []
    
    def add_check(self, name: str, passed: bool, details: str = "", fix: str = ""):
        self.checks.append({
            "name": name,
            "passed": passed,
            "details": details,
            "fix": fix,
        })
        if not passed:
            self.passed = False
            self.errors.append(f"{name}: {details}")
    
    def add_warning(self, message: str):
        self.warnings.append(message)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "passed": self.passed,
            "checks": self.checks,
            "warnings": self.warnings,
            "errors": self.errors,
            "summary": {
                "total_checks": len(self.checks),
                "passed_checks": sum(1 for c in self.checks if c["passed"]),
                "failed_checks": sum(1 for c in self.checks if not c["passed"]),
            },
        }


async def run_build_quality_test(
    file_tree: Dict[str, str],
    expected_file_count: int,
    scope: str = "medium",
    platform: str = "phaser+js",
) -> BuildQualityReport:
    """Run comprehensive quality checks on a game build (CC2-6).
    
    Checks:
    - File count vs expected ratio
    - constants.js exists in every service
    - No placeholder strings (YOUR_VALUE_HERE, undefined)
    - docker-compose.yml is valid YAML
    - README.md was generated
    """
    report = BuildQualityReport()
    
    # Check 1: File count vs expected ratio
    actual_count = len(file_tree)
    report.add_check(
        name="File Count Check",
        passed=actual_count >= expected_file_count,
        details=f"Expected {expected_file_count}+ files, got {actual_count}",
        fix=f"Add more systems or files to reach {expected_file_count}+ files" if actual_count < expected_file_count else "",
    )
    
    # Check 2: constants.js exists in every service directory
    service_dirs = set()
    for path in file_tree.keys():
        parts = path.split('/')
        if len(parts) > 1:
            service_dirs.add(parts[0])
    
    missing_constants = []
    for service_dir in service_dirs:
        has_constants = any(
            path.startswith(f"{service_dir}/") and "constants.js" in path
            for path in file_tree.keys()
        )
        if not has_constants:
            missing_constants.append(service_dir)
    
    if missing_constants:
        report.add_check(
            name="Constants Check",
            passed=False,
            details=f"constants.js missing in: {', '.join(missing_constants)}",
            fix="Ensure every service has a constants.js file with numerical values from manifest",
        )
    else:
        report.add_check(
            name="Constants Check",
            passed=True,
            details=f"constants.js found in all {len(service_dirs)} services",
        )
    
    # Check 3: No placeholder strings
    placeholder_patterns = [
        "YOUR_VALUE_HERE",
        "TODO",
        "FIXME",
        "undefined",
        "null",
        "PLACEHOLDER",
        "REPLACE_ME",
    ]
    
    files_with_placeholders = []
    for path, content in file_tree.items():
        for pattern in placeholder_patterns:
            if pattern in content:
                files_with_placeholders.append(f"{path} (contains {pattern})")
                break
    
    if files_with_placeholders:
        report.add_check(
            name="Placeholder Check",
            passed=False,
            details=f"Placeholders found in: {', '.join(files_with_placeholders[:5])}",
            fix="Replace all placeholders with actual values from the GDD",
        )
    else:
        report.add_check(
            name="Placeholder Check",
            passed=True,
            details="No placeholder strings found",
        )
    
    # Check 4: docker-compose.yml is valid YAML
    if "docker-compose.yml" in file_tree:
        try:
            yaml.safe_load(file_tree["docker-compose.yml"])
            report.add_check(
                name="Docker Compose Valid",
                passed=True,
                details="docker-compose.yml is valid YAML",
            )
        except yaml.YAMLError as e:
            report.add_check(
                name="Docker Compose Valid",
                passed=False,
                details=f"docker-compose.yml is invalid: {str(e)}",
                fix="Fix YAML syntax in docker-compose.yml",
            )
    else:
        report.add_check(
            name="Docker Compose Exists",
            passed=False,
            details="docker-compose.yml not found in file tree",
            fix="Generate docker-compose.yml for the game",
        )
    
    # Check 5: README.md was generated
    if "README.md" in file_tree:
        readme_content = file_tree["README.md"]
        has_setup = "setup" in readme_content.lower() or "install" in readme_content.lower()
        report.add_check(
            name="README Check",
            passed=True,
            details=f"README.md found ({len(readme_content)} chars)" + (" with setup instructions" if has_setup else ""),
        )
    else:
        report.add_check(
            name="README Check",
            passed=False,
            details="README.md not found in file tree",
            fix="Generate README.md with setup and deployment instructions",
        )
    
    # Check 6: Service directory structure for epic scope
    if scope == "epic":
        expected_services = ["auth", "world", "persistence", "game"]
        found_services = [d for d in service_dirs if any(exp in d for exp in expected_services)]
        report.add_check(
            name="Epic Scope Services",
            passed=len(found_services) >= 4,
            details=f"Found {len(found_services)} service directories: {', '.join(found_services)}",
            fix="Ensure 4+ service directories exist for epic scope",
        )
    
    # Check 7: Test files exist
    test_files = [path for path in file_tree.keys() if "test" in path.lower() or path.endswith(".test.js")]
    report.add_check(
        name="Test Files Check",
        passed=len(test_files) > 0,
        details=f"Found {len(test_files)} test files",
        fix="Add test files for each system",
    )
    
    return report

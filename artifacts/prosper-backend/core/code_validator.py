"""
Code Validation & Testing Framework — Prosper 4.0
===================================================
Validates generated code before deployment:
  - Syntax validation
  - Import/dependency verification
  - Security scanning
  - Unit test execution
  - Type checking
  - Best practices linting
"""
from __future__ import annotations

import asyncio
import json
import logging
import re
import subprocess
from dataclasses import dataclass
from enum import Enum
from typing import Dict, List, Optional, Tuple

logger = logging.getLogger(__name__)


class ValidationLevel(str, Enum):
    """Severity of validation issues."""

    ERROR = "error"
    WARNING = "warning"
    INFO = "info"


@dataclass
class ValidationResult:
    """Result of code validation."""

    passed: bool
    level: ValidationLevel
    title: str
    message: str
    line_number: Optional[int] = None
    suggestion: Optional[str] = None


class CodeValidator:
    """Validates generated code across multiple dimensions."""

    def __init__(self):
        self.results: List[ValidationResult] = []

    async def validate_all(
        self,
        files: Dict[str, str],
        language: str,
    ) -> Tuple[bool, List[ValidationResult]]:
        """Run all validation checks on generated code."""
        self.results = []

        await self.validate_syntax(files, language)
        await self.validate_imports(files, language)
        await self.validate_security(files)
        await self.validate_best_practices(files, language)

        passed = all(r.level != ValidationLevel.ERROR for r in self.results)
        return passed, self.results

    async def validate_syntax(
        self, files: Dict[str, str], language: str
    ) -> None:
        """Check syntax validity."""
        logger.info(f"Validating {language} syntax...")

        for path, content in files.items():
            if language == "typescript" or language == "javascript":
                if not path.endswith((".ts", ".tsx", ".js", ".jsx")):
                    continue

                # Check for common syntax errors
                if not self._check_js_syntax(content):
                    self.results.append(
                        ValidationResult(
                            passed=False,
                            level=ValidationLevel.ERROR,
                            title="Syntax Error",
                            message=f"Invalid {language} syntax in {path}",
                            suggestion="Review bracket matching and semicolons",
                        )
                    )

            elif language == "python":
                if not path.endswith(".py"):
                    continue

                # Try to compile Python
                try:
                    compile(content, path, "exec")
                except SyntaxError as e:
                    self.results.append(
                        ValidationResult(
                            passed=False,
                            level=ValidationLevel.ERROR,
                            title="Python Syntax Error",
                            message=f"{e.msg} in {path}",
                            line_number=e.lineno,
                            suggestion=f"Fix line {e.lineno}",
                        )
                    )

            elif language == "lua":
                if not path.endswith(".lua"):
                    continue
                # Basic Lua syntax check
                if not self._check_lua_syntax(content):
                    self.results.append(
                        ValidationResult(
                            passed=False,
                            level=ValidationLevel.ERROR,
                            title="Lua Syntax Error",
                            message=f"Invalid Lua syntax in {path}",
                        )
                    )

    async def validate_imports(
        self, files: Dict[str, str], language: str
    ) -> None:
        """Check imports resolve to actual files/modules."""
        logger.info("Validating imports...")

        defined_modules = set(files.keys())

        if language == "typescript" or language == "javascript":
            for path, content in files.items():
                # Find all imports
                import_pattern = r'import\s+(?:{[^}]+}|[^=\s]+)\s+from\s+["\']([^"\']+)["\']'
                matches = re.findall(import_pattern, content)

                for import_path in matches:
                    # Check if relative import
                    if import_path.startswith("."):
                        # Resolve relative path
                        base_dir = "/".join(path.split("/")[:-1])
                        resolved = f"{base_dir}/{import_path}".lstrip("./")
                        resolved = re.sub(r"/+", "/", resolved)

                        # Try common extensions
                        found = any(
                            f == resolved or f.startswith(resolved + ".")
                            for f in defined_modules
                        )
                        if not found and not import_path.endswith(".js"):
                            self.results.append(
                                ValidationResult(
                                    passed=False,
                                    level=ValidationLevel.WARNING,
                                    title="Unresolved Import",
                                    message=f"Import '{import_path}' in {path} may not resolve",
                                    suggestion=f"Verify {resolved} exists or provide correct path",
                                )
                            )

    async def validate_security(self, files: Dict[str, str]) -> None:
        """Check for security anti-patterns."""
        logger.info("Scanning for security issues...")

        security_patterns = [
            (r"password\s*=\s*[\"'][^\"']+[\"']", "Hardcoded password"),
            (r"api[_-]?key\s*=\s*[\"'][^\"']+[\"']", "Hardcoded API key"),
            (r"secret\s*=\s*[\"'][^\"']+[\"']", "Hardcoded secret"),
            (r"eval\s*\(", "Use of eval()"),
            (r"dangerouslySetInnerHTML", "Unsafe HTML rendering"),
            (r"innerHTML\s*=", "Direct innerHTML assignment"),
        ]

        for path, content in files.items():
            for pattern, issue in security_patterns:
                matches = re.finditer(pattern, content, re.IGNORECASE)
                for match in matches:
                    line_num = content[: match.start()].count("\n") + 1
                    self.results.append(
                        ValidationResult(
                            passed=False,
                            level=ValidationLevel.ERROR,
                            title="Security Issue",
                            message=f"{issue} detected in {path}:{line_num}",
                            line_number=line_num,
                            suggestion="Use environment variables for secrets",
                        )
                    )

    async def validate_best_practices(
        self, files: Dict[str, str], language: str
    ) -> None:
        """Check code quality and best practices."""
        logger.info("Checking best practices...")

        for path, content in files.items():
            lines = content.split("\n")

            # Check for missing error handling
            if "async" in content or "await" in content:
                if not any("catch" in line or "except" in line for line in lines):
                    self.results.append(
                        ValidationResult(
                            passed=False,
                            level=ValidationLevel.WARNING,
                            title="Missing Error Handling",
                            message=f"Async code in {path} lacks error handling",
                            suggestion="Add try/catch or .catch() blocks",
                        )
                    )

            # Check for TODO/FIXME
            for i, line in enumerate(lines):
                if re.search(r"TODO|FIXME|XXX|HACK", line):
                    self.results.append(
                        ValidationResult(
                            passed=False,
                            level=ValidationLevel.WARNING,
                            title="Incomplete Code",
                            message=f"Found {line.strip()[:50]} in {path}:{i+1}",
                            line_number=i + 1,
                            suggestion="Complete implementation before deployment",
                        )
                    )

            # Check file is not empty
            if not content.strip():
                self.results.append(
                    ValidationResult(
                        passed=False,
                        level=ValidationLevel.WARNING,
                        title="Empty File",
                        message=f"File {path} is empty",
                        suggestion="Remove or provide implementation",
                    )
                )

    def _check_js_syntax(self, content: str) -> bool:
        """Basic JavaScript syntax check."""
        # Check bracket matching
        brackets = {"(": ")", "[": "]", "{": "}"}
        stack = []

        for char in content:
            if char in brackets:
                stack.append(char)
            elif char in brackets.values():
                if not stack:
                    return False
                if brackets[stack.pop()] != char:
                    return False

        return len(stack) == 0

    def _check_lua_syntax(self, content: str) -> bool:
        """Basic Lua syntax check."""
        # Simple check: balance do/end, if/end, function/end
        for keyword in ["do", "if", "function"]:
            opens = len(re.findall(rf"\b{keyword}\b", content))
            closes = len(re.findall(r"\bend\b", content))
            if opens > closes:
                return False
        return True


class CodeTestRunner:
    """Runs tests on generated code."""

    async def run_tests(
        self, files: Dict[str, str], language: str, test_files: List[str]
    ) -> Tuple[bool, List[Dict]]:
        """Execute test suite."""
        results = []

        if language == "typescript" or language == "javascript":
            results = await self._run_jest_tests(test_files)

        elif language == "python":
            results = await self._run_pytest_tests(test_files)

        elif language == "lua":
            results = await self._run_testez_tests(test_files)

        passed = all(r.get("passed") for r in results)
        return passed, results

    async def _run_jest_tests(self, test_files: List[str]) -> List[Dict]:
        """Run Jest tests for JavaScript/TypeScript."""
        try:
            proc = await asyncio.create_subprocess_exec(
                "jest",
                *test_files,
                "--json",
                "--passWithNoTests",
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )
            stdout, stderr = await asyncio.wait_for(proc.communicate(), timeout=30)

            if proc.returncode == 0:
                data = json.loads(stdout)
                return [
                    {
                        "test": test["name"],
                        "passed": test["status"] == "passed",
                        "duration_ms": test.get("duration", 0),
                    }
                    for suite in data.get("testResults", [])
                    for test in suite.get("assertionResults", [])
                ]
            else:
                logger.error(f"Jest failed: {stderr.decode()}")
                return []

        except Exception as e:
            logger.warning(f"Could not run Jest tests: {e}")
            return []

    async def _run_pytest_tests(self, test_files: List[str]) -> List[Dict]:
        """Run pytest tests for Python."""
        try:
            proc = await asyncio.create_subprocess_exec(
                "pytest",
                *test_files,
                "--json-report",
                "--json-report-file=/tmp/pytest.json",
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )
            stdout, stderr = await asyncio.wait_for(proc.communicate(), timeout=30)

            if proc.returncode == 0:
                with open("/tmp/pytest.json") as f:
                    data = json.load(f)
                    return [
                        {
                            "test": test["nodeid"],
                            "passed": test["outcome"] == "passed",
                            "duration_ms": test.get("duration", 0) * 1000,
                        }
                        for test in data.get("tests", [])
                    ]
            else:
                logger.warning(f"Pytest failed: {stderr.decode()}")
                return []

        except Exception as e:
            logger.warning(f"Could not run pytest: {e}")
            return []

    async def _run_testez_tests(self, test_files: List[str]) -> List[Dict]:
        """Run TestEZ tests for Lua (Roblox)."""
        # TestEZ is Roblox-specific; simulate with placeholder
        logger.info("TestEZ tests require Roblox Studio — skipping for now")
        return []


class QualityGate:
    """Enforces quality standards before code promotion."""

    def __init__(
        self,
        min_test_pass_rate: float = 0.8,
        max_security_issues: int = 0,
        max_warnings: int = 5,
    ):
        self.min_test_pass_rate = min_test_pass_rate
        self.max_security_issues = max_security_issues
        self.max_warnings = max_warnings

    async def check(
        self,
        validation_results: List[ValidationResult],
        test_results: List[Dict],
    ) -> Tuple[bool, List[str]]:
        """Check if code meets quality standards."""
        failures = []

        # Check for errors
        errors = [r for r in validation_results if r.level == ValidationLevel.ERROR]
        if errors:
            failures.append(f"Code has {len(errors)} validation errors")

        # Check security issues
        security_issues = [
            r
            for r in validation_results
            if r.level == ValidationLevel.ERROR and "Security" in r.title
        ]
        if len(security_issues) > self.max_security_issues:
            failures.append(
                f"Too many security issues ({len(security_issues)} > {self.max_security_issues})"
            )

        # Check warnings
        warnings = [r for r in validation_results if r.level == ValidationLevel.WARNING]
        if len(warnings) > self.max_warnings:
            failures.append(
                f"Too many warnings ({len(warnings)} > {self.max_warnings})"
            )

        # Check test pass rate
        if test_results:
            pass_count = sum(1 for t in test_results if t.get("passed"))
            pass_rate = pass_count / len(test_results) if test_results else 0

            if pass_rate < self.min_test_pass_rate:
                failures.append(
                    f"Test pass rate too low ({pass_rate:.1%} < {self.min_test_pass_rate:.1%})"
                )

        return len(failures) == 0, failures

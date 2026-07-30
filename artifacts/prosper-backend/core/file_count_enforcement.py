"""
File Count Enforcement — Prosper v5.51
====================================
CC1-5: File Count Enforcement

After a build completes, verify file count matches the scope ratio.

Rules:
- Epic scope must produce 120+ files minimum
- If under target: log which services produced fewer files than expected and retry those services
- Report: expected vs actual file count per service

This ensures that Prosper v5.51 produces rich, complete game builds with
real values from the GDD, not placeholder files.
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from core.build_manifest_generator import BuildManifest
from core.scope_router import ScopeRouter, ScopeTemplate, ServerTemplate


# =============================================================================
# DATA MODELS
# =============================================================================

@dataclass
class ServiceFileReport:
    """File count report for a single service."""
    service_name: str
    expected_files: int
    actual_files: int
    files: List[str] = field(default_factory=list)
    status: str = "pending"  # pending, pass, fail, retry

    @property
    def is_pass(self) -> bool:
        return self.actual_files >= self.expected_files

    @property
    def deficit(self) -> int:
        return max(0, self.expected_files - self.actual_files)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "service_name": self.service_name,
            "expected_files": self.expected_files,
            "actual_files": self.actual_files,
            "deficit": self.deficit,
            "status": self.status,
            "files": self.files,
        }


@dataclass
class FileCountReport:
    """Complete file count enforcement report."""
    scope: str
    server_count: int
    min_files: int
    max_files: int
    total_expected: int
    total_actual: int
    services: List[ServiceFileReport] = field(default_factory=list)
    passed: bool = False
    message: str = ""
    retry_services: List[str] = field(default_factory=list)

    @property
    def deficit(self) -> int:
        return max(0, self.min_files - self.total_actual)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "scope": self.scope,
            "server_count": self.server_count,
            "min_files": self.min_files,
            "max_files": self.max_files,
            "total_expected": self.total_expected,
            "total_actual": self.total_actual,
            "deficit": self.deficit,
            "passed": self.passed,
            "message": self.message,
            "retry_services": self.retry_services,
            "services": [s.to_dict() for s in self.services],
        }

    def to_json(self, indent: int = 2) -> str:
        return json.dumps(self.to_dict(), indent=indent)


# =============================================================================
# EXPECTED FILE COUNTS BY SERVICE
# =============================================================================

# Expected file counts per service for each scope
# These are based on the scope ratio table from the plan:
# Small: ~20 files, Medium: ~50, Large: ~90, Epic: 120-165+

# For epic scope (Celaris reference), each service should produce approximately:
# 120 files / 11 services = ~11 files per service minimum
# 165 files / 11 services = ~15 files per service average

# Service-specific expected file counts for epic scope
EPIC_SERVICE_FILE_COUNTS: Dict[str, int] = {
    # Core services
    "auth": 5,
    "user-management": 5,
    "session": 3,
    "credentials": 3,

    # Combat services
    "combat": 15,
    "damage-calculator": 8,
    "hit-detection": 8,
    "weapons": 10,

    # World services
    "world": 12,
    "movement": 10,
    "navigation": 8,
    "warp": 5,
    "collision": 5,

    # Economy services
    "economy": 12,
    "market": 8,
    "trade": 6,
    "crafting": 10,
    "inventory": 8,
    "nation": 10,
    "coalition": 6,

    # Social services
    "chat": 5,
    "matchmaking": 5,
    "persistence": 8,

    # Default for unknown services
    "default": 5,
}

# Scale factors for other scopes
SCOPE_SCALE_FACTORS: Dict[str, float] = {
    "epic": 1.0,
    "large": 0.75,
    "medium": 0.5,
    "small": 0.25,
}


# =============================================================================
# FILE COUNT ENFORCER
# =============================================================================

class FileCountEnforcer:
    """
    Enforces file count requirements based on scope.

    Usage:
        enforcer = FileCountEnforcer(manifest, router)
        report = enforcer.enforce(file_tree)
        if not report.passed:
            # Retry services that failed
            enforcer.retry_failed_services(file_tree, report)
    """

    def __init__(
        self,
        manifest: BuildManifest,
        router: Optional[ScopeRouter] = None,
    ):
        """
        Initialize the enforcer.

        Args:
            manifest: The build manifest
            router: Optional ScopeRouter (will be created if not provided)
        """
        self.manifest = manifest
        self.router = router or ScopeRouter(manifest)
        self._service_file_counts: Dict[str, int] = {}

    def enforce(self, file_tree: Dict[str, str]) -> FileCountReport:
        """
        Enforce file count requirements.

        Args:
            file_tree: Dictionary of file paths to content (from the build)

        Returns:
            FileCountReport with validation results
        """
        # Count files per service
        service_counts = self._count_files_per_service(file_tree)

        # Get expected counts per service
        expected_counts = self._get_expected_counts()

        # Build service reports
        services = []
        retry_services = []
        total_expected = 0
        total_actual = 0

        for service_name, actual_count in service_counts.items():
            expected = expected_counts.get(service_name, expected_counts.get("default", 5))
            total_expected += expected
            total_actual += actual_count

            # Get files for this service
            service_files = [
                f for f in file_tree.keys()
                if f.startswith(service_name) or service_name in f
            ]

            report = ServiceFileReport(
                service_name=service_name,
                expected_files=expected,
                actual_files=actual_count,
                files=service_files,
            )

            if actual_count >= expected:
                report.status = "pass"
            elif actual_count > 0:
                report.status = "fail"
                retry_services.append(service_name)
            else:
                report.status = "fail"
                retry_services.append(service_name)

            services.append(report)

        # Check overall pass/fail
        template = self.router.get_template()
        passed = total_actual >= template.min_files

        # For epic scope, must have 120+ files
        if self.manifest.scope == "epic":
            passed = passed and total_actual >= 120

        report = FileCountReport(
            scope=self.manifest.scope,
            server_count=self.router.get_server_count(),
            min_files=template.min_files,
            max_files=template.max_files,
            total_expected=total_expected,
            total_actual=total_actual,
            services=services,
            passed=passed,
            retry_services=retry_services,
        )

        # Generate message
        if passed:
            report.message = (
                f"File count enforcement PASSED. "
                f"Total: {total_actual} files (expected >= {template.min_files})"
            )
        else:
            deficit = template.min_files - total_actual
            report.message = (
                f"File count enforcement FAILED. "
                f"Total: {total_actual} files (expected >= {template.min_files}, deficit: {deficit})"
            )

        return report

    def _count_files_per_service(self, file_tree: Dict[str, str]) -> Dict[str, int]:
        """
        Count files per service from the file tree.

        Args:
            file_tree: Dictionary of file paths to content

        Returns:
            Dictionary mapping service names to file counts
        """
        counts: Dict[str, int] = {}

        for file_path in file_tree.keys():
            # Extract service name from file path
            # File paths are typically like: "services/combat/combat.js"
            parts = file_path.split('/')

            # Look for service directory
            for part in parts:
                if part in self.manifest.services:
                    counts[part] = counts.get(part, 0) + 1
                    break
            else:
                # If no service directory found, try to infer from filename
                filename = file_path.split('/')[-1]
                service_prefix = filename.split('_')[0] or filename.split('.')[0]
                if service_prefix in self.manifest.services:
                    counts[service_prefix] = counts.get(service_prefix, 0) + 1
                else:
                    # Count as "other"
                    counts["other"] = counts.get("other", 0) + 1

        return counts

    def _get_expected_counts(self) -> Dict[str, int]:
        """
        Get expected file counts per service based on scope.

        Returns:
            Dictionary mapping service names to expected file counts
        """
        scale_factor = SCOPE_SCALE_FACTORS.get(
            self.manifest.scope.lower(),
            SCOPE_SCALE_FACTORS["epic"]
        )

        counts = {}
        for service in self.manifest.services:
            # Get base count for epic scope
            base_count = EPIC_SERVICE_FILE_COUNTS.get(
                service.lower(),
                EPIC_SERVICE_FILE_COUNTS["default"]
            )
            # Scale based on scope
            expected = max(1, int(base_count * scale_factor))
            counts[service] = expected

        return counts

    def get_deficit_services(self, file_tree: Dict[str, str]) -> List[str]:
        """
        Get list of services that have fewer files than expected.

        Args:
            file_tree: Dictionary of file paths to content

        Returns:
            List of service names that need more files
        """
        report = self.enforce(file_tree)
        return report.retry_services

    def should_retry(self, file_tree: Dict[str, str]) -> bool:
        """
        Check if any services should be retried.

        Args:
            file_tree: Dictionary of file paths to content

        Returns:
            True if there are services to retry
        """
        return len(self.get_deficit_services(file_tree)) > 0

    def get_retry_list(self, file_tree: Dict[str, str]) -> List[str]:
        """
        Get list of services to retry.

        Args:
            file_tree: Dictionary of file paths to content

        Returns:
            List of service names to retry
        """
        return self.get_deficit_services(file_tree)


# =============================================================================
# FILE COUNT VALIDATOR (for use in conductor)
# =============================================================================

class FileCountValidator:
    """
    Simple validator for file count requirements.

    This is a lightweight version for quick validation without full enforcement.
    """

    @staticmethod
    def validate(manifest: BuildManifest, file_count: int) -> Dict[str, Any]:
        """
        Validate file count against scope requirements.

        Args:
            manifest: The build manifest
            file_count: The actual file count

        Returns:
            Validation result dictionary
        """
        router = ScopeRouter(manifest)
        template = router.get_template()

        min_files = template.min_files
        max_files = template.max_files

        # For epic scope, enforce 120+ minimum
        if manifest.scope == "epic":
            min_files = max(min_files, 120)

        is_valid = min_files <= file_count <= max_files

        return {
            "valid": is_valid,
            "file_count": file_count,
            "min_files": min_files,
            "max_files": max_files,
            "scope": manifest.scope,
            "message": (
                f"File count {file_count} is within range [{min_files}, {max_files}]"
                if is_valid
                else f"File count {file_count} is OUTSIDE range [{min_files}, {max_files}]"
            ),
        }


# =============================================================================
# SINGLETON AND CONVENIENCE FUNCTIONS
# =============================================================================

def create_enforcer(
    manifest: BuildManifest,
    router: Optional[ScopeRouter] = None,
) -> FileCountEnforcer:
    """
    Create a FileCountEnforcer for a given manifest.

    Usage:
        from core.file_count_enforcement import create_enforcer
        enforcer = create_enforcer(manifest)
        report = enforcer.enforce(file_tree)
    """
    return FileCountEnforcer(manifest, router)


def enforce_file_count(
    manifest: BuildManifest,
    file_tree: Dict[str, str],
) -> FileCountReport:
    """
    Convenience function to enforce file count requirements.

    Usage:
        from core.file_count_enforcement import enforce_file_count
        report = enforce_file_count(manifest, file_tree)
        if not report.passed:
            print(f"Failed: {report.message}")
    """
    enforcer = FileCountEnforcer(manifest)
    return enforcer.enforce(file_tree)


def validate_file_count(
    manifest: BuildManifest,
    file_count: int,
) -> Dict[str, Any]:
    """
    Convenience function to validate file count.

    Usage:
        from core.file_count_enforcement import validate_file_count
        result = validate_file_count(manifest, 150)
        if not result["valid"]:
            print(result["message"])
    """
    return FileCountValidator.validate(manifest, file_count)


# =============================================================================
# EXPORT
# =============================================================================

__all__ = [
    "FileCountEnforcer",
    "FileCountValidator",
    "FileCountReport",
    "ServiceFileReport",
    "create_enforcer",
    "enforce_file_count",
    "validate_file_count",
    "EPIC_SERVICE_FILE_COUNTS",
    "SCOPE_SCALE_FACTORS",
]

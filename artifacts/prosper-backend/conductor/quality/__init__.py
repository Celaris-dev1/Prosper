"""
Quality Control Package — Prosper Conductor
===========================================
Technical quality validation layers to prevent incomplete/wrong-platform builds.

Layers:
- Platform validation: ensures decomposer chooses correct platform
- Completeness validation: detects placeholders, missing entry points, incomplete implementations
"""

from .platform_validator import (
    PlatformValidationResult,
    validate_platform_match,
    detect_platform_from_spec,
    detect_platform_from_plan,
    enforce_platform_on_units,
    resolve_platform,
    _PLATFORM_NORMALIZE,
)

from .completeness_validator import (
    CompletenessResult,
    validate_completeness,
    format_completeness_report,
)

__all__ = [
    "PlatformValidationResult",
    "validate_platform_match",
    "detect_platform_from_spec",
    "detect_platform_from_plan",
    "enforce_platform_on_units",
    "resolve_platform",
    "_PLATFORM_NORMALIZE",
    "CompletenessResult",
    "validate_completeness",
    "format_completeness_report",
]

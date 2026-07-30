"""
API Key Security
Redacts API keys from logs, errors, and responses.
"""

import os
import re
import logging
from typing import Any, Dict
from functools import wraps

logger = logging.getLogger(__name__)

# Patterns for sensitive data
API_KEY_PATTERNS = [
    r"sk-[a-zA-Z0-9]{20,}",  # OpenAI keys
    r"anthropic-api-key-[a-zA-Z0-9]{20,}",  # Anthropic keys
    r"Bearer\s+[a-zA-Z0-9_\-\.]{20,}",  # Bearer tokens
    r"api_key[\"']?\s*[:=]\s*[\"']?[a-zA-Z0-9_\-]{20,}",  # Generic api_key
]

SENSITIVE_FIELDS = [
    "api_key",
    "api_secret",
    "password",
    "token",
    "secret",
    "authorization",
    "auth",
]


class SecureFormatter(logging.Formatter):
    """Log formatter that redacts sensitive data."""

    def format(self, record: logging.LogRecord) -> str:
        """Format log record with sensitive data redacted."""
        # Redact message
        record.msg = self._redact(str(record.msg))

        # Don't modify args - let the standard formatter handle formatting
        # The issue was converting args to strings which breaks %d format specifiers

        return super().format(record)

    def _redact(self, text: str) -> str:
        """Redact sensitive data from text."""
        for pattern in API_KEY_PATTERNS:
            text = re.sub(pattern, "[REDACTED]", text, flags=re.IGNORECASE)
        return text


def configure_logging_security():
    """Configure all loggers to use secure formatter."""
    for logger_name in logging.root.manager.loggerDict:
        logger_instance = logging.getLogger(logger_name)
        for handler in logger_instance.handlers:
            if handler.formatter:
                # Only replace if it's the default format, not already secure
                if not isinstance(handler.formatter, SecureFormatter):
                    handler.setFormatter(SecureFormatter("%(asctime)s - %(name)s - %(levelname)s - %(message)s"))


def redact_dict(data: Dict[str, Any]) -> Dict[str, Any]:
    """Redact sensitive fields in dictionary."""
    redacted = data.copy()

    for key, value in redacted.items():
        key_lower = key.lower()

        # Check if field is sensitive
        is_sensitive = any(
            sensitive in key_lower
            for sensitive in SENSITIVE_FIELDS
        )

        if is_sensitive and value:
            if isinstance(value, str):
                redacted[key] = "[REDACTED]"
            elif isinstance(value, dict):
                redacted[key] = redact_dict(value)
            elif isinstance(value, list):
                redacted[key] = [
                    redact_dict(item) if isinstance(item, dict) else "[REDACTED]"
                    for item in value
                ]

    return redacted


def redact_string(text: str) -> str:
    """Redact sensitive data from string."""
    for pattern in API_KEY_PATTERNS:
        text = re.sub(pattern, "[REDACTED]", text, flags=re.IGNORECASE)

    for field in SENSITIVE_FIELDS:
        # Pattern: field="value" or field='value' or field:value
        pattern = rf'{field}["\']?\s*[:=]\s*["\']?[^\s,}}"\']+'
        text = re.sub(pattern, f'{field}="[REDACTED]"', text, flags=re.IGNORECASE)

    return text


def secure_log(level: str = "info"):
    """Decorator to securely log function calls."""
    def decorator(func):
        @wraps(func)
        async def async_wrapper(*args, **kwargs):
            # Log call (redacted)
            safe_kwargs = redact_dict(kwargs)
            logger.log(getattr(logging, level.upper()), f"→ {func.__name__}({safe_kwargs})")

            try:
                result = await func(*args, **kwargs)
                # Log success (redacted)
                safe_result = redact_dict(result) if isinstance(result, dict) else result
                logger.log(getattr(logging, level.upper()), f"✓ {func.__name__} completed")
                return result
            except Exception as e:
                # Log error (redacted)
                logger.error(f"✗ {func.__name__} failed: {redact_string(str(e))}")
                raise

        @wraps(func)
        def sync_wrapper(*args, **kwargs):
            safe_kwargs = redact_dict(kwargs)
            logger.log(getattr(logging, level.upper()), f"→ {func.__name__}({safe_kwargs})")

            try:
                result = func(*args, **kwargs)
                logger.log(getattr(logging, level.upper()), f"✓ {func.__name__} completed")
                return result
            except Exception as e:
                logger.error(f"✗ {func.__name__} failed: {redact_string(str(e))}")
                raise

        import asyncio
        if asyncio.iscoroutinefunction(func):
            return async_wrapper
        return sync_wrapper

    return decorator


def sanitize_error_response(error: Exception) -> Dict[str, Any]:
    """Create safe error response with sensitive data removed."""
    error_str = str(error)
    safe_error = redact_string(error_str)

    return {
        "error": safe_error,
        "type": error.__class__.__name__,
        "timestamp": None,
    }


__all__ = [
    "SecureFormatter",
    "configure_logging_security",
    "redact_dict",
    "redact_string",
    "secure_log",
    "sanitize_error_response",
]

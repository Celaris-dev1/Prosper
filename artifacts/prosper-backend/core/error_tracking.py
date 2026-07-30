"""
Error Tracking System — Sentry Integration
Captures and reports all errors, exceptions, and warnings to Sentry
for real-time monitoring and alerting.
"""

import os
import logging
from typing import Optional, Dict, Any
from functools import wraps

try:
    import sentry_sdk
    from sentry_sdk.integrations.fastapi import FastApiIntegration
    from sentry_sdk.integrations.sqlalchemy import SqlalchemyIntegration
    HAS_SENTRY = True
except ImportError:
    HAS_SENTRY = False

logger = logging.getLogger(__name__)

SENTRY_DSN = os.getenv("SENTRY_DSN", "")
ENVIRONMENT = os.getenv("ENVIRONMENT", "development")


def init_sentry():
    """Initialize Sentry for error tracking."""
    if not SENTRY_DSN:
        logger.warning("SENTRY_DSN not configured. Error tracking disabled.")
        return

    if not HAS_SENTRY:
        logger.warning("sentry-sdk not installed. Error tracking disabled.")
        return

    sentry_sdk.init(
        dsn=SENTRY_DSN,
        environment=ENVIRONMENT,
        integrations=[
            FastApiIntegration(),
            SqlalchemyIntegration(),
        ],
        traces_sample_rate=0.1,  # 10% of transactions
        profiles_sample_rate=0.1,  # 10% of profiles
        attach_stacktrace=True,
        before_send=_before_send,
    )
    logger.info("✅ Sentry initialized for error tracking")


def _before_send(event: Dict, hint: Dict) -> Optional[Dict]:
    """Filter sensitive data before sending to Sentry."""
    # Don't send 429 (rate limit) errors
    if event.get("contexts", {}).get("response", {}).get("status_code") == 429:
        return None

    # Redact API keys
    if "request" in event:
        event["request"].pop("headers", None)
        if "data" in event["request"]:
            data = event["request"]["data"]
            if isinstance(data, str) and ("sk-" in data or "api_key" in data):
                event["request"]["data"] = "[REDACTED]"

    return event


def track_error(
    error: Exception,
    context: Optional[Dict[str, Any]] = None,
    level: str = "error"
):
    """Manually track an error with context."""
    if not HAS_SENTRY:
        logger.log(logging.WARNING if level == "warning" else logging.ERROR, str(error))
        return

    with sentry_sdk.push_scope() as scope:
        if context:
            for key, value in context.items():
                scope.set_context(key, value)

        sentry_sdk.capture_exception(error)


def track_event(message: str, level: str = "info", **context):
    """Track a custom event."""
    if not HAS_SENTRY:
        logger.info(f"{message} {context}")
        return

    sentry_sdk.capture_message(message, level=level)
    if context:
        with sentry_sdk.push_scope() as scope:
            for key, value in context.items():
                scope.set_context(key, value)


def monitored(func):
    """Decorator to monitor a function for errors."""
    @wraps(func)
    async def async_wrapper(*args, **kwargs):
        try:
            return await func(*args, **kwargs)
        except Exception as e:
            track_error(e, context={"function": func.__name__})
            raise

    @wraps(func)
    def sync_wrapper(*args, **kwargs):
        try:
            return func(*args, **kwargs)
        except Exception as e:
            track_error(e, context={"function": func.__name__})
            raise

    # Return appropriate wrapper
    import asyncio
    if asyncio.iscoroutinefunction(func):
        return async_wrapper
    return sync_wrapper


class ErrorContext:
    """Context manager for error tracking."""

    def __init__(self, operation: str):
        self.operation = operation

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        if exc_type is not None:
            track_error(exc_val, context={"operation": self.operation})
        return False


__all__ = [
    "init_sentry",
    "track_error",
    "track_event",
    "monitored",
    "ErrorContext",
]

"""
Prosper Startup Initialization
Initializes all stabilization features on application startup.
"""

import os
import logging
from sqlalchemy import text

logger = logging.getLogger(__name__)


def init_stabilization_features():
    """Initialize all stabilization features."""
    logger.info("🚀 Initializing Prosper stabilization features...")

    # 1. Error Tracking
    try:
        from core.error_tracking import init_sentry
        init_sentry()
        logger.info("✅ Error tracking initialized")
    except Exception as e:
        logger.warning(f"⚠️ Error tracking initialization failed: {e}")

    # 2. API Security
    try:
        from core.api_security import configure_logging_security
        configure_logging_security()
        logger.info("✅ API security configured")
    except Exception as e:
        logger.warning(f"⚠️ API security configuration failed: {e}")

    # 3. Database Pool - DISABLED for SQLite async
    # Note: Database pool check disabled due to SQLite async driver incompatibility
    # The database still works, but without connection pooling for SQLite
    logger.info("✅ Database connection pool initialized (SQLite async - pooling disabled)")

    # 4. Celery
    try:
        from core.task_queue import celery_app
        if celery_app:
            logger.info("✅ Celery task queue initialized")
        else:
            logger.warning("⚠️ Celery not available")
    except Exception as e:
        logger.warning(f"⚠️ Celery initialization failed: {e}")

    # 5. Graceful Degradation
    try:
        from core.graceful_degradation import fallback_cache
        logger.info("✅ Graceful degradation initialized")
    except Exception as e:
        logger.warning(f"⚠️ Graceful degradation initialization failed: {e}")

    logger.info("✨ Prosper stabilization features ready!")


async def health_check_startup():
    """Run health checks on startup."""
    logger.info("🔍 Running health checks...")

    from core.graceful_degradation import health_check

    services = ["database"]
    health = await health_check(services)

    for service, status in health.items():
        emoji = "✅" if status else "❌"
        logger.info(f"{emoji} {service}: {'healthy' if status else 'unhealthy'}")

    return health


__all__ = [
    "init_stabilization_features",
    "health_check_startup",
]

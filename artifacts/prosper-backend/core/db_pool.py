"""
Database Connection Pooling
Manages connection pool for PostgreSQL with proper configuration
for production workloads.
"""

import os
import logging
from typing import Optional

from sqlalchemy import create_engine, pool, event, text
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.pool import QueuePool, NullPool

logger = logging.getLogger(__name__)

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "sqlite+aiosqlite:///./prosper.db"
)
ENVIRONMENT = os.getenv("ENVIRONMENT", "development")

# Connection pool configuration
POOL_SIZE = int(os.getenv("DB_POOL_SIZE", "20"))
MAX_OVERFLOW = int(os.getenv("DB_MAX_OVERFLOW", "10"))
POOL_TIMEOUT = int(os.getenv("DB_POOL_TIMEOUT", "30"))
POOL_RECYCLE = int(os.getenv("DB_POOL_RECYCLE", "3600"))  # 1 hour
POOL_PRE_PING = os.getenv("DB_POOL_PRE_PING", "true").lower() == "true"


def get_engine():
    """Create SQLAlchemy engine with proper pooling."""
    init_db()  # Initialize on first call
    if ENVIRONMENT == "testing":
        # Use NullPool for testing (no connection pooling)
        poolclass = NullPool
        kwargs = {}
    else:
        # Check if using SQLite with async driver
        is_sqlite_async = DATABASE_URL.startswith("sqlite+aiosqlite")
        is_sqlite = DATABASE_URL.startswith("sqlite")

        # For async SQLite, we must use async engine with NullPool
        if is_sqlite_async:
            # Use async engine for aiosqlite
            engine = create_async_engine(
                DATABASE_URL,
                echo=False,  # Set to True for SQL logging in development
                pool_pre_ping=True,
            )
            logger.info(f"✅ Async database engine created for SQLite: {DATABASE_URL}")
            return engine
        elif is_sqlite:
            # SQLite doesn't support pool_size, max_overflow, timeout, recycle, pre_ping
            poolclass = NullPool
            kwargs = {}
        else:
            # Use QueuePool for PostgreSQL
            poolclass = QueuePool
            kwargs = {
                "pool_size": POOL_SIZE,
                "max_overflow": MAX_OVERFLOW,
                "timeout": POOL_TIMEOUT,
                "recycle": POOL_RECYCLE,
                "pre_ping": POOL_PRE_PING,
            }

    engine = create_engine(
        DATABASE_URL,
        poolclass=poolclass,
        echo=False,  # Set to True for SQL logging in development
        **kwargs
    )

    # Log pool events (for debugging)
    @event.listens_for(engine, "connect")
    def receive_connect(dbapi_conn, connection_record):
        logger.debug(f"✓ Database connection established (pool: {engine.pool.size()})")

    @event.listens_for(engine, "close")
    def receive_close(dbapi_conn, connection_record):
        logger.debug("✓ Database connection closed")

    @event.listens_for(engine, "detach")
    def receive_detach(dbapi_conn, connection_record):
        logger.warning("⚠ Database connection detached (pool issue?)")

    logger.info(
        f"✅ Database engine created with pool: "
        f"size={POOL_SIZE}, overflow={MAX_OVERFLOW}, recycle={POOL_RECYCLE}s"
    )

    return engine


# Create engine and session factory (lazy initialization)
engine = None
SessionLocal = None


def init_db():
    """Initialize database engine (called on first use)."""
    global engine, SessionLocal
    if engine is None:
        # Use async engine for aiosqlite, sync for others
        if DATABASE_URL.startswith("sqlite+aiosqlite"):
            from sqlalchemy.ext.asyncio import create_async_engine
            engine = create_async_engine(
                DATABASE_URL,
                echo=False,
                pool_pre_ping=True,
            )
        else:
            from sqlalchemy import create_engine, pool
            poolclass = NullPool if DATABASE_URL.startswith("sqlite") else QueuePool
            engine = create_engine(
                DATABASE_URL,
                poolclass=poolclass,
                echo=False,
            )
        SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def get_db() -> Session:
    """Dependency for FastAPI to get database session."""
    db = SessionLocal()
    try:
        yield db
    except Exception as e:
        db.rollback()
        logger.error(f"Database error: {e}")
        raise
    finally:
        db.close()


def get_db_sync() -> Session:
    """Get a database session (synchronous)."""
    return SessionLocal()


def close_db():
    """Close all database connections."""
    engine.dispose()
    logger.info("✓ Database connections closed")


__all__ = [
    "engine",
    "SessionLocal",
    "get_db",
    "get_db_sync",
    "close_db",
]

"""
Persistent Storage Layer — Prosper 4.0
========================================
Uses SQLAlchemy for reliable job tracking, metrics, and audit logs.
Supports SQLite (dev), PostgreSQL (prod), MySQL.

Provides:
  - Job state persistence
  - Audit trail for all operations
  - Cost tracking per job/provider
  - Metrics aggregation
  - Automatic cleanup of old records
"""
from __future__ import annotations

import json
import logging
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional

from sqlalchemy import (
    JSON, Boolean, Column, DateTime, Float, ForeignKey, Integer, String, Text, create_engine, select
)
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import declarative_base, relationship, sessionmaker

logger = logging.getLogger(__name__)

Base = declarative_base()


# ── Database Models ───────────────────────────────────────────────────────────

class JobRecord(Base):
    """Persistent record of a build/conductor job."""

    __tablename__ = "jobs"

    id = Column(String(36), primary_key=True)
    project_id = Column(String(255), nullable=False, index=True)
    job_type = Column(String(50), nullable=False)  # conductor | game_conductor | build
    title = Column(String(255), nullable=False)
    status = Column(String(50), nullable=False, default="pending")  # pending|running|done|failed
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    started_at = Column(DateTime)
    ended_at = Column(DateTime)
    duration_seconds = Column(Float)

    # Content
    spec = Column(JSON)  # The original spec/plan
    result = Column(JSON)  # Final output
    error = Column(Text)  # Error message if failed

    # Tracking
    total_cost_usd = Column(Float, default=0.0)
    primary_provider = Column(String(50))  # Which provider succeeded
    total_retries = Column(Integer, default=0)

    # Relationships
    events = relationship("JobEvent", back_populates="job", cascade="all, delete-orphan")
    metrics_logs = relationship("MetricsLog", back_populates="job", cascade="all, delete-orphan")

    def to_dict(self) -> Dict:
        return {
            "id": self.id,
            "project_id": self.project_id,
            "job_type": self.job_type,
            "title": self.title,
            "status": self.status,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "started_at": self.started_at.isoformat() if self.started_at else None,
            "ended_at": self.ended_at.isoformat() if self.ended_at else None,
            "duration_seconds": self.duration_seconds,
            "total_cost_usd": self.total_cost_usd,
            "primary_provider": self.primary_provider,
            "total_retries": self.total_retries,
        }


class JobEvent(Base):
    """Audit trail for job events."""

    __tablename__ = "job_events"

    id = Column(Integer, primary_key=True, autoincrement=True)
    job_id = Column(String(36), ForeignKey("jobs.id"), nullable=False, index=True)
    timestamp = Column(DateTime, nullable=False, default=datetime.utcnow)
    event_type = Column(String(50), nullable=False)  # started|progress|completed|error
    message = Column(Text)
    details = Column(JSON)

    job = relationship("JobRecord", back_populates="events")

    def to_dict(self) -> Dict:
        return {
            "id": self.id,
            "job_id": self.job_id,
            "timestamp": self.timestamp.isoformat(),
            "event_type": self.event_type,
            "message": self.message,
            "details": self.details,
        }


class MetricsLog(Base):
    """Per-job metrics snapshot."""

    __tablename__ = "metrics_logs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    job_id = Column(String(36), ForeignKey("jobs.id"), nullable=False, index=True)
    provider_name = Column(String(50), nullable=False)
    timestamp = Column(DateTime, nullable=False, default=datetime.utcnow)

    total_requests = Column(Integer, default=0)
    successful_requests = Column(Integer, default=0)
    failed_requests = Column(Integer, default=0)
    total_cost_usd = Column(Float, default=0.0)
    avg_latency_ms = Column(Float, default=0.0)
    tokens_used = Column(Integer, default=0)

    job = relationship("JobRecord", back_populates="metrics_logs")

    def to_dict(self) -> Dict:
        return {
            "job_id": self.job_id,
            "provider_name": self.provider_name,
            "timestamp": self.timestamp.isoformat(),
            "total_requests": self.total_requests,
            "successful_requests": self.successful_requests,
            "failed_requests": self.failed_requests,
            "total_cost_usd": self.total_cost_usd,
            "avg_latency_ms": self.avg_latency_ms,
            "tokens_used": self.tokens_used,
        }


class TestResult(Base):
    """Validation/test results for generated code."""

    __tablename__ = "test_results"

    id = Column(Integer, primary_key=True, autoincrement=True)
    job_id = Column(String(36), ForeignKey("jobs.id"), nullable=False, index=True)
    test_name = Column(String(255), nullable=False)
    passed = Column(Boolean, nullable=False)
    timestamp = Column(DateTime, nullable=False, default=datetime.utcnow)
    output = Column(Text)
    error = Column(Text)

    def to_dict(self) -> Dict:
        return {
            "id": self.id,
            "job_id": self.job_id,
            "test_name": self.test_name,
            "passed": self.passed,
            "timestamp": self.timestamp.isoformat(),
            "output": self.output,
            "error": self.error,
        }


# ── Database Connection Manager ────────────────────────────────────────────────

class DatabaseManager:
    """Manages async SQLAlchemy database connections."""

    def __init__(self, database_url: str = "sqlite+aiosqlite:///./prosper.db"):
        """
        Initialize database manager.
        
        database_url examples:
          - sqlite+aiosqlite:///./prosper.db (SQLite, file-based)
          - postgresql+asyncpg://user:pass@localhost/prosper (PostgreSQL)
          - mysql+aiomysql://user:pass@localhost/prosper (MySQL)
        """
        self.database_url = database_url
        self.engine = None
        self.async_session = None

    async def connect(self):
        """Initialize database engine and create tables."""
        self.engine = create_async_engine(
            self.database_url,
            echo=False,  # Set to True for SQL debugging
            pool_pre_ping=True,
        )

        # Create tables
        async with self.engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)

        self.async_session = sessionmaker(
            self.engine, class_=AsyncSession, expire_on_commit=False
        )
        logger.info(f"✓ Database connected: {self.database_url}")

    async def disconnect(self):
        """Close database connections."""
        if self.engine:
            await self.engine.dispose()
            logger.info("✓ Database disconnected")

    async def session(self) -> AsyncSession:
        """Get a new async session."""
        return self.async_session()

    # ── Job Operations ────────────────────────────────────────────────────

    async def create_job(
        self,
        job_id: str,
        project_id: str,
        job_type: str,
        title: str,
        spec: Optional[Dict] = None,
    ) -> JobRecord:
        """Create a new job record."""
        async with await self.session() as session:
            job = JobRecord(
                id=job_id,
                project_id=project_id,
                job_type=job_type,
                title=title,
                spec=spec,
                created_at=datetime.utcnow(),
            )
            session.add(job)
            await session.commit()
            return job

    async def get_job(self, job_id: str) -> Optional[JobRecord]:
        """Retrieve a job by ID."""
        async with await self.session() as session:
            result = await session.execute(select(JobRecord).where(JobRecord.id == job_id))
            return result.scalar_one_or_none()

    async def list_jobs(
        self,
        project_id: Optional[str] = None,
        status: Optional[str] = None,
        limit: int = 100,
    ) -> List[JobRecord]:
        """List jobs with optional filtering."""
        async with await self.session() as session:
            query = select(JobRecord)
            if project_id:
                query = query.where(JobRecord.project_id == project_id)
            if status:
                query = query.where(JobRecord.status == status)
            query = query.order_by(JobRecord.created_at.desc()).limit(limit)
            result = await session.execute(query)
            return result.scalars().all()

    async def update_job_status(
        self,
        job_id: str,
        status: str,
        result: Optional[Dict] = None,
        error: Optional[str] = None,
        total_cost_usd: float = 0.0,
        primary_provider: Optional[str] = None,
    ):
        """Update job status and metadata."""
        async with await self.session() as session:
            job = await session.execute(select(JobRecord).where(JobRecord.id == job_id))
            job = job.scalar_one_or_none()
            if not job:
                raise ValueError(f"Job {job_id} not found")

            job.status = status
            if result:
                job.result = result
            if error:
                job.error = error
            if total_cost_usd:
                job.total_cost_usd = total_cost_usd
            if primary_provider:
                job.primary_provider = primary_provider

            if status == "running" and not job.started_at:
                job.started_at = datetime.utcnow()
            elif status in ("done", "failed") and not job.ended_at:
                job.ended_at = datetime.utcnow()
                if job.started_at:
                    job.duration_seconds = (
                        job.ended_at - job.started_at
                    ).total_seconds()

            await session.commit()

    # ── Event Operations ──────────────────────────────────────────────────

    async def log_event(
        self,
        job_id: str,
        event_type: str,
        message: str,
        details: Optional[Dict] = None,
    ):
        """Log an event for a job."""
        async with await self.session() as session:
            event = JobEvent(
                job_id=job_id,
                event_type=event_type,
                message=message,
                details=details,
            )
            session.add(event)
            await session.commit()

    async def get_job_events(self, job_id: str) -> List[JobEvent]:
        """Get all events for a job."""
        async with await self.session() as session:
            result = await session.execute(
                select(JobEvent)
                .where(JobEvent.job_id == job_id)
                .order_by(JobEvent.timestamp)
            )
            return result.scalars().all()

    # ── Metrics Operations ────────────────────────────────────────────────

    async def log_metrics(self, job_id: str, metrics: Dict):
        """Log provider metrics for a job."""
        async with await self.session() as session:
            log = MetricsLog(
                job_id=job_id,
                **metrics,
            )
            session.add(log)
            await session.commit()

    async def get_metrics_summary(self, job_id: str) -> Dict:
        """Get aggregated metrics for a job."""
        async with await self.session() as session:
            result = await session.execute(
                select(MetricsLog)
                .where(MetricsLog.job_id == job_id)
                .order_by(MetricsLog.timestamp)
            )
            logs = result.scalars().all()

            return {
                "total_cost_usd": sum(l.total_cost_usd for l in logs),
                "total_requests": sum(l.total_requests for l in logs),
                "failed_requests": sum(l.failed_requests for l in logs),
                "avg_latency_ms": (
                    sum(l.avg_latency_ms for l in logs) / len(logs)
                    if logs
                    else 0
                ),
                "total_tokens": sum(l.tokens_used for l in logs),
                "by_provider": {
                    l.provider_name: {
                        "cost": l.total_cost_usd,
                        "requests": l.total_requests,
                        "latency_ms": l.avg_latency_ms,
                    }
                    for l in logs
                },
            }

    # ── Test Operations ──────────────────────────────────────────────────

    async def log_test_result(
        self,
        job_id: str,
        test_name: str,
        passed: bool,
        output: str = "",
        error: str = "",
    ):
        """Log a test result for generated code."""
        async with await self.session() as session:
            result = TestResult(
                job_id=job_id,
                test_name=test_name,
                passed=passed,
                output=output,
                error=error,
            )
            session.add(result)
            await session.commit()

    async def get_test_results(self, job_id: str) -> List[TestResult]:
        """Get all test results for a job."""
        async with await self.session() as session:
            result = await session.execute(
                select(TestResult).where(TestResult.job_id == job_id)
            )
            return result.scalars().all()

    async def get_test_summary(self, job_id: str) -> Dict:
        """Get test summary for a job."""
        async with await self.session() as session:
            result = await session.execute(
                select(TestResult).where(TestResult.job_id == job_id)
            )
            tests = result.scalars().all()

            passed = sum(1 for t in tests if t.passed)
            total = len(tests)

            return {
                "total_tests": total,
                "passed": passed,
                "failed": total - passed,
                "pass_rate": (passed / total * 100) if total > 0 else 0,
                "tests": [t.to_dict() for t in tests],
            }

    # ── Cleanup Operations ────────────────────────────────────────────────

    async def cleanup_old_jobs(self, days: int = 30):
        """Delete jobs older than N days."""
        async with await self.session() as session:
            cutoff = datetime.utcnow() - timedelta(days=days)
            await session.execute(
                select(JobRecord).where(JobRecord.created_at < cutoff)
            )
            await session.commit()
            logger.info(f"✓ Cleaned up jobs older than {days} days")


# ── Global Instance ───────────────────────────────────────────────────────────

_global_db: Optional[DatabaseManager] = None


def get_database_manager(
    database_url: str = None,
) -> DatabaseManager:
    """Get or create the global database manager."""
    global _global_db
    if _global_db is None:
        _global_db = DatabaseManager(
            database_url or "sqlite+aiosqlite:///./prosper.db"
        )
    return _global_db

"""
Database Models - Persistent storage for jobs, metrics, users, webhooks
Prosper 4.0 Production Ready
"""

from sqlalchemy import (
    Column, String, Integer, Float, DateTime, Boolean, JSON, Text,
    ForeignKey, Enum, Index, UniqueConstraint, LargeBinary, func
)
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship
from datetime import datetime
import enum

Base = declarative_base()


# ────────────────────────────────────────────────────────────────────────────
# TIER 1: JOBS & QUEUE (CRITICAL)
# ────────────────────────────────────────────────────────────────────────────

class JobStatus(str, enum.Enum):
    """Job execution status"""
    QUEUED = "queued"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"
    PAUSED = "paused"


class Job(Base):
    """Job record - tracks all executed jobs"""
    __tablename__ = "jobs"
    
    id = Column(String(36), primary_key=True)  # UUID
    status = Column(Enum(JobStatus), default=JobStatus.QUEUED, index=True)
    created_at = Column(DateTime, default=datetime.utcnow, index=True)
    started_at = Column(DateTime, nullable=True)
    ended_at = Column(DateTime, nullable=True)
    
    # Job definition
    job_type = Column(String(100), index=True)
    project_id = Column(String(36), nullable=True, index=True)
    payload = Column(JSON, nullable=True)  # Input parameters
    
    # Results
    result = Column(JSON, nullable=True)  # Output data
    error = Column(Text, nullable=True)
    progress_percent = Column(Integer, default=0)
    
    # Metrics
    duration_seconds = Column(Float, nullable=True)
    cost_usd = Column(Float, default=0.0)
    token_count = Column(Integer, default=0)
    
    # Retry information
    retry_count = Column(Integer, default=0)
    max_retries = Column(Integer, default=3)
    
    # Relationships
    events = relationship("JobEvent", back_populates="job", cascade="all, delete-orphan")
    metrics = relationship("MetricEvent", back_populates="job", cascade="all, delete-orphan")
    
    __table_args__ = (
        Index('ix_jobs_status_created', 'status', 'created_at'),
        Index('ix_jobs_project_status', 'project_id', 'status'),
    )


class JobEvent(Base):
    """Job event audit log"""
    __tablename__ = "job_events"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    job_id = Column(String(36), ForeignKey('jobs.id'), index=True)
    event_type = Column(String(50), index=True)  # started, progressed, completed, failed
    event_data = Column(JSON, nullable=True)
    timestamp = Column(DateTime, default=datetime.utcnow, index=True)
    
    job = relationship("Job", back_populates="events")
    
    __table_args__ = (
        Index('ix_job_events_timestamp', 'timestamp'),
    )


# ────────────────────────────────────────────────────────────────────────────
# TIER 2: METRICS & ANALYTICS (CRITICAL)
# ────────────────────────────────────────────────────────────────────────────

class MetricEvent(Base):
    """Metrics events for analytics and cost tracking"""
    __tablename__ = "metrics_events"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    job_id = Column(String(36), ForeignKey('jobs.id'), nullable=True, index=True)
    
    timestamp = Column(DateTime, default=datetime.utcnow, index=True)
    provider = Column(String(50), index=True)  # openai, anthropic, etc
    model = Column(String(100), nullable=True)
    
    # Cost tracking
    cost_usd = Column(Float)
    input_tokens = Column(Integer, default=0)
    output_tokens = Column(Integer, default=0)
    total_tokens = Column(Integer, default=0)
    
    # Status
    status = Column(String(20), index=True)  # success, error, timeout
    duration_ms = Column(Integer, nullable=True)
    
    job = relationship("Job", back_populates="metrics")
    
    __table_args__ = (
        Index('ix_metrics_timestamp_provider', 'timestamp', 'provider'),
        Index('ix_metrics_cost_tracking', 'timestamp', 'cost_usd'),
    )


class Alert(Base):
    """System alerts for monitoring and notifications"""
    __tablename__ = "alerts"
    
    id = Column(String(36), primary_key=True)  # UUID
    severity = Column(String(20), index=True)  # info, warning, error, critical
    message = Column(Text)
    category = Column(String(50), nullable=True, index=True)
    
    created_at = Column(DateTime, default=datetime.utcnow, index=True)
    resolved_at = Column(DateTime, nullable=True)
    
    # Additional context
    context = Column(JSON, nullable=True)
    auto_resolved = Column(Boolean, default=False)


# ────────────────────────────────────────────────────────────────────────────
# TIER 3: WEBHOOKS & SUBSCRIPTIONS (MEDIUM)
# ────────────────────────────────────────────────────────────────────────────

class WebhookEndpoint(Base):
    """Webhook endpoint registration"""
    __tablename__ = "webhook_endpoints"
    
    id = Column(String(36), primary_key=True)  # UUID
    user_id = Column(String(36), ForeignKey('users.id'), index=True)
    
    url = Column(String(500))  # Should be encrypted
    events = Column(JSON)  # List of subscribed events
    
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    last_fired_at = Column(DateTime, nullable=True)
    
    user = relationship("User", back_populates="webhooks")
    logs = relationship("WebhookLog", back_populates="endpoint", cascade="all, delete-orphan")
    
    __table_args__ = (
        Index('ix_webhook_user_active', 'user_id', 'is_active'),
    )


class WebhookLog(Base):
    """Webhook execution logs for debugging"""
    __tablename__ = "webhook_logs"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    webhook_id = Column(String(36), ForeignKey('webhook_endpoints.id'), index=True)
    
    event = Column(String(100))
    payload = Column(JSON)  # What was sent
    response_code = Column(Integer, nullable=True)
    response_body = Column(Text, nullable=True)
    retry_count = Column(Integer, default=0)
    timestamp = Column(DateTime, default=datetime.utcnow, index=True)
    
    endpoint = relationship("WebhookEndpoint", back_populates="logs")
    
    __table_args__ = (
        Index('ix_webhook_logs_timestamp', 'timestamp'),
    )


# ────────────────────────────────────────────────────────────────────────────
# TIER 4: USERS & AUTH (SECURITY)
# ────────────────────────────────────────────────────────────────────────────

class User(Base):
    """User account"""
    __tablename__ = "users"
    
    id = Column(String(36), primary_key=True)  # UUID
    email = Column(String(255), unique=True, index=True)
    password_hash = Column(String(255))  # bcrypt hash
    
    # User info
    name = Column(String(255), nullable=True)
    role = Column(String(50), default="user")  # admin, user, viewer
    
    # Scopes/permissions (JSON array)
    scopes = Column(JSON, default=[])
    
    # Status
    is_active = Column(Boolean, default=True)
    email_verified = Column(Boolean, default=False)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    last_login_at = Column(DateTime, nullable=True)
    
    # Relationships
    api_keys = relationship("APIKey", back_populates="user", cascade="all, delete-orphan")
    webhooks = relationship("WebhookEndpoint", back_populates="user", cascade="all, delete-orphan")
    audit_logs = relationship("AuditLog", back_populates="user", cascade="all, delete-orphan")
    
    __table_args__ = (
        Index('ix_user_email_active', 'email', 'is_active'),
    )


class APIKey(Base):
    """API key for programmatic access"""
    __tablename__ = "api_keys"
    
    id = Column(String(36), primary_key=True)  # UUID
    user_id = Column(String(36), ForeignKey('users.id'), index=True)
    
    key_hash = Column(String(64), unique=True)  # SHA256 hash of actual key
    name = Column(String(255))  # Friendly name
    
    created_at = Column(DateTime, default=datetime.utcnow)
    last_used_at = Column(DateTime, nullable=True)
    is_active = Column(Boolean, default=True)
    
    # Expiry (optional)
    expires_at = Column(DateTime, nullable=True)
    
    user = relationship("User", back_populates="api_keys")
    usage = relationship("APIKeyUsage", back_populates="api_key", cascade="all, delete-orphan")
    
    __table_args__ = (
        Index('ix_api_keys_user_active', 'user_id', 'is_active'),
        UniqueConstraint('user_id', 'name', name='uq_api_key_user_name'),
    )


class APIKeyUsage(Base):
    """API key usage tracking for billing"""
    __tablename__ = "api_key_usage"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    api_key_id = Column(String(36), ForeignKey('api_keys.id'), index=True)
    
    endpoint = Column(String(255))
    request_count = Column(Integer, default=1)
    
    # Hourly aggregation
    hour = Column(DateTime, index=True)  # Rounded to hour
    
    api_key = relationship("APIKey", back_populates="usage")
    
    __table_args__ = (
        Index('ix_api_usage_hour', 'hour'),
        UniqueConstraint('api_key_id', 'endpoint', 'hour', name='uq_api_usage_hourly'),
    )


# ────────────────────────────────────────────────────────────────────────────
# TIER 5: LICENSE MANAGEMENT
# ────────────────────────────────────────────────────────────────────────────

class License(Base):
    """License record"""
    __tablename__ = "licenses"
    
    id = Column(String(36), primary_key=True)  # UUID
    key_hash = Column(String(64), unique=True, index=True)  # SHA256 hash
    
    customer_id = Column(String(100), index=True)
    customer_email = Column(String(255), index=True)
    
    # Scopes purchased (JSON array)
    scopes = Column(JSON)
    
    # Expiry information
    expiry_date = Column(DateTime, nullable=True)
    activated_at = Column(DateTime, nullable=True, index=True)
    
    # Status
    is_active = Column(Boolean, default=True)
    revoked_at = Column(DateTime, nullable=True)
    
    # Paystack reference
    paystack_reference = Column(String(255), nullable=True, unique=True)
    
    created_at = Column(DateTime, default=datetime.utcnow)


# ────────────────────────────────────────────────────────────────────────────
# TIER 6: AUDIT LOGGING
# ────────────────────────────────────────────────────────────────────────────

class AuditLog(Base):
    """Audit log for security and compliance"""
    __tablename__ = "audit_logs"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(String(36), ForeignKey('users.id'), nullable=True, index=True)
    
    action = Column(String(100), index=True)  # login, create, update, delete, etc
    resource_type = Column(String(100))  # user, job, project, etc
    resource_id = Column(String(255), nullable=True)
    
    # Details
    description = Column(Text)
    changes = Column(JSON, nullable=True)  # What changed
    ip_address = Column(String(45), nullable=True)  # IPv4 or IPv6
    
    timestamp = Column(DateTime, default=datetime.utcnow, index=True)
    
    user = relationship("User", back_populates="audit_logs")
    
    __table_args__ = (
        Index('ix_audit_timestamp_action', 'timestamp', 'action'),
        Index('ix_audit_resource', 'resource_type', 'resource_id'),
    )

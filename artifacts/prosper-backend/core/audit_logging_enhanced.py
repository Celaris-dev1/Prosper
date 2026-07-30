"""
Comprehensive Audit Logging System
===================================
Immutable audit trail for all security-relevant events.
Logs cannot be modified or deleted - only archived.
"""

import secrets
from datetime import datetime
from enum import Enum
from typing import Optional, Dict, Any, List
from sqlalchemy import Column, String, DateTime, Text, Integer, Index
import json
import logging

logger = logging.getLogger(__name__)

from core.database_models import Base


class AuditAction(str, Enum):
    """Audit-trackable actions"""
    
    # Authentication
    AUTH_LOGIN = "auth_login"
    AUTH_LOGIN_FAILED = "auth_login_failed"
    AUTH_LOGOUT = "auth_logout"
    AUTH_TOKEN_GENERATED = "auth_token_generated"
    AUTH_TOKEN_REVOKED = "auth_token_revoked"
    
    # API Keys
    APIKEY_CREATED = "apikey_created"
    APIKEY_USED = "apikey_used"
    APIKEY_REVOKED = "apikey_revoked"
    APIKEY_ROTATED = "apikey_rotated"
    APIKEY_SCOPE_CHANGED = "apikey_scope_changed"
    
    # Resources
    RESOURCE_CREATE = "resource_create"
    RESOURCE_UPDATE = "resource_update"
    RESOURCE_DELETE = "resource_delete"
    RESOURCE_READ = "resource_read"
    
    # Operations
    JOB_CREATED = "job_created"
    JOB_EXECUTED = "job_executed"
    JOB_FAILED = "job_failed"
    JOB_CANCELLED = "job_cancelled"
    
    # Security
    SECURITY_SCAN = "security_scan"
    THREAT_DETECTED = "threat_detected"
    IP_BLOCKED = "ip_blocked"
    RATELIMIT_EXCEEDED = "ratelimit_exceeded"
    
    # Configuration
    CONFIG_CHANGED = "config_changed"
    LICENSE_ACTIVATED = "license_activated"
    LICENSE_REVOKED = "license_revoked"
    
    # Data
    EXPORT_INITIATED = "export_initiated"
    BULK_DELETE = "bulk_delete"
    DATA_ENCRYPTION_KEY_ROTATED = "encryption_key_rotated"


class AuditLog(Base):
    """Immutable audit log entry"""
    __tablename__ = "audit_logs"
    
    # Immutable identity
    id = Column(String(32), primary_key=True, default=lambda: f"audit_{secrets.token_hex(8)}")
    timestamp = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)
    
    # Event details
    action = Column(String(50), nullable=False, index=True)  # AuditAction enum
    resource_type = Column(String(50), index=True)  # "job", "license", "api_key", etc.
    resource_id = Column(String(255), index=True)
    
    # Actor
    actor = Column(String(255), index=True)  # user_id, api_key_id, system, anonymous
    actor_type = Column(String(50))  # user, api_key, system, external
    
    # Source
    ip_address = Column(String(45), index=True)  # IPv4 or IPv6
    user_agent = Column(String(500))
    request_id = Column(String(64), index=True)  # Correlation ID
    
    # Changes (JSON)
    old_value = Column(Text)  # JSON of previous state (only for updates)
    new_value = Column(Text)  # JSON of new state
    changes = Column(Text)  # JSON diff if update
    
    # Result
    status = Column(String(20))  # success, failure, partial
    error_message = Column(Text)
    
    # HTTP context
    http_method = Column(String(10))
    http_path = Column(String(500))
    http_status_code = Column(Integer)
    duration_ms = Column(Integer)
    
    # Security context
    is_suspicious = Column(String(1), default="N")  # Y/N for flagged events
    security_flags = Column(Text)  # JSON array of ["ip_changed", "large_export", ...]
    
    # Compliance
    __table_args__ = (
        Index('idx_timestamp_action', 'timestamp', 'action'),
        Index('idx_resource', 'resource_type', 'resource_id'),
        Index('idx_actor', 'actor', 'actor_type'),
    )


class AuditLogger:
    """Immutable audit logging interface"""
    
    def __init__(self, db):
        self.db = db
    
    async def log(
        self,
        action: AuditAction,
        resource_type: Optional[str] = None,
        resource_id: Optional[str] = None,
        actor: Optional[str] = None,
        actor_type: str = "user",
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None,
        request_id: Optional[str] = None,
        old_value: Optional[Dict[str, Any]] = None,
        new_value: Optional[Dict[str, Any]] = None,
        status: str = "success",
        error_message: Optional[str] = None,
        http_method: Optional[str] = None,
        http_path: Optional[str] = None,
        http_status_code: Optional[int] = None,
        duration_ms: int = 0,
        is_suspicious: bool = False,
        security_flags: Optional[List[str]] = None
    ) -> str:
        """
        Log an audit event (immutable)
        
        Args:
            action: AuditAction enum value
            resource_type: Type of resource affected
            resource_id: ID of resource affected
            actor: User/API key/system that performed action
            actor_type: "user", "api_key", "system", "external"
            ip_address: Source IP address
            user_agent: User agent string
            request_id: Correlation ID for tracing
            old_value: Previous state (dict or None)
            new_value: New state (dict or None)
            status: "success", "failure", "partial"
            error_message: Error details if failed
            http_method: HTTP method (GET, POST, etc.)
            http_path: API endpoint path
            http_status_code: HTTP response code
            duration_ms: Request duration
            is_suspicious: Flag for suspicious activity
            security_flags: List of security concerns
        
        Returns:
            Log entry ID for correlation
        """
        
        # Calculate changes if update
        changes = None
        if action == AuditAction.RESOURCE_UPDATE and old_value and new_value:
            changes = self._calculate_diff(old_value, new_value)
        
        # Create log entry
        log_entry = AuditLog(
            action=action.value,
            resource_type=resource_type,
            resource_id=resource_id,
            actor=actor or "anonymous",
            actor_type=actor_type,
            ip_address=ip_address,
            user_agent=user_agent,
            request_id=request_id,
            old_value=json.dumps(old_value) if old_value else None,
            new_value=json.dumps(new_value) if new_value else None,
            changes=json.dumps(changes) if changes else None,
            status=status,
            error_message=error_message,
            http_method=http_method,
            http_path=http_path,
            http_status_code=http_status_code,
            duration_ms=duration_ms,
            is_suspicious="Y" if is_suspicious else "N",
            security_flags=json.dumps(security_flags) if security_flags else None
        )
        
        self.db.add(log_entry)
        await self.db.commit()
        
        # Log to application logger
        log_msg = f"[AUDIT] {action.value}: {resource_type}/{resource_id} by {actor} from {ip_address}"
        if status == "failure":
            logger.error(f"{log_msg} - ERROR: {error_message}")
        elif is_suspicious:
            logger.warning(f"{log_msg} - SUSPICIOUS: {security_flags}")
        else:
            logger.info(log_msg)
        
        return log_entry.id
    
    @staticmethod
    def _calculate_diff(old: Dict, new: Dict) -> Dict[str, tuple]:
        """Calculate what changed between old and new values"""
        changes = {}
        all_keys = set(old.keys()) | set(new.keys())
        
        for key in all_keys:
            old_val = old.get(key)
            new_val = new.get(key)
            
            if old_val != new_val:
                changes[key] = {
                    "old": old_val,
                    "new": new_val
                }
        
        return changes
    
    async def get_logs(
        self,
        actor: Optional[str] = None,
        resource_id: Optional[str] = None,
        action: Optional[AuditAction] = None,
        limit: int = 100,
        offset: int = 0
    ) -> List[AuditLog]:
        """Query audit logs (read-only)"""
        query = self.db.query(AuditLog)
        
        if actor:
            query = query.filter(AuditLog.actor == actor)
        if resource_id:
            query = query.filter(AuditLog.resource_id == resource_id)
        if action:
            query = query.filter(AuditLog.action == action.value)
        
        return await query.order_by(
            AuditLog.timestamp.desc()
        ).limit(limit).offset(offset).all()
    
    async def get_suspicious_logs(self, limit: int = 100):
        """Get flagged suspicious activities"""
        return await self.db.query(AuditLog).filter(
            AuditLog.is_suspicious == "Y"
        ).order_by(AuditLog.timestamp.desc()).limit(limit).all()

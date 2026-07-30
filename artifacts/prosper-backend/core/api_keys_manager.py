"""
Secure API Key Management
==========================
Generate, validate, and manage API keys with expiration, scoping, and IP whitelisting.
Keys are hashed using SHA256 - never stored in plain text.
"""

import secrets
import hashlib
from datetime import datetime, timedelta
from typing import Optional, Tuple, List
from sqlalchemy import Column, String, DateTime, Boolean, Integer, ForeignKey
from sqlalchemy.orm import relationship
import logging

logger = logging.getLogger(__name__)

# Placeholder for Base - import from your actual db module
from core.database_models import Base


class APIKey(Base):
    """Secure API key storage - keys are hashed, never stored plain"""
    __tablename__ = "api_keys"
    
    id = Column(String(32), primary_key=True)
    key_hash = Column(String(64), unique=True, nullable=False, index=True)  # SHA256
    name = Column(String(255), nullable=False)
    description = Column(String(1000))
    
    # Metadata
    created_at = Column(DateTime, default=datetime.utcnow, index=True)
    created_by = Column(String(255))  # User/admin that created it
    last_used = Column(DateTime, nullable=True)
    expires_at = Column(DateTime, nullable=True, index=True)
    
    # Status
    is_active = Column(Boolean, default=True, index=True)
    revoked_at = Column(DateTime, nullable=True)
    revoked_by = Column(String(255))
    
    # Limits
    rate_limit = Column(Integer, default=1000)  # requests/hour
    requests_count = Column(Integer, default=0)  # Total requests made
    
    # Access control
    scopes = Column(String(1000))  # comma-separated: "api.read,job.write,license.read"
    ip_whitelist = Column(String(2000))  # comma-separated IPs
    allowed_origins = Column(String(2000))  # comma-separated domains
    
    # Audit
    last_rotated = Column(DateTime)
    rotation_required = Column(Boolean, default=False)


class APIKeyManager:
    """Manage API key lifecycle securely"""
    
    @staticmethod
    def generate_key() -> Tuple[str, str]:
        """
        Generate new API key pair
        
        Returns:
            Tuple of (readable_key, hash_for_storage)
        
        Example:
            key, key_hash = APIKeyManager.generate_key()
            # key = "sk_live_abc123xyz..." (give to user)
            # key_hash = "sha256hash..." (store in database)
        """
        # Generate 32 bytes = 43 chars in urlsafe base64
        raw_key = f"sk_{'prod' if secrets.randbelow(2) else 'test'}_{secrets.token_urlsafe(32)}"
        key_hash = hashlib.sha256(raw_key.encode()).hexdigest()
        return raw_key, key_hash
    
    @staticmethod
    async def validate_key(
        db,
        key: str,
        ip_addr: str,
        origin: str = None
    ) -> Tuple[bool, Optional[APIKey], str]:
        """
        Validate API key for request
        
        Args:
            db: Database session
            key: API key from request header
            ip_addr: Client IP address
            origin: Request origin/referer
        
        Returns:
            Tuple of (valid: bool, api_key: APIKey or None, reason: str)
        """
        if not key:
            return False, None, "Missing API key"
        
        # Hash the provided key
        key_hash = hashlib.sha256(key.encode()).hexdigest()
        
        # Look up in database
        api_key = await db.query(APIKey).filter(
            APIKey.key_hash == key_hash
        ).first()
        
        if not api_key:
            logger.warning(f"Invalid API key attempted: {key_hash[:8]}...")
            return False, None, "Invalid API key"
        
        # Check if active
        if not api_key.is_active:
            return False, None, "API key is inactive"
        
        # Check if revoked
        if api_key.revoked_at:
            return False, None, "API key has been revoked"
        
        # Check expiration
        if api_key.expires_at and api_key.expires_at < datetime.utcnow():
            return False, None, "API key has expired"
        
        # Check if rotation required
        if api_key.rotation_required:
            logger.warning(f"Key rotation required: {api_key.name}")
            return False, None, "Key rotation required - please generate new key"
        
        # Check IP whitelist
        if api_key.ip_whitelist:
            allowed_ips = [ip.strip() for ip in api_key.ip_whitelist.split(",")]
            if ip_addr not in allowed_ips:
                logger.warning(f"IP blocked for key {api_key.name}: {ip_addr}")
                return False, None, f"IP {ip_addr} not whitelisted"
        
        # Check origin whitelist
        if api_key.allowed_origins and origin:
            allowed_origins = [o.strip() for o in api_key.allowed_origins.split(",")]
            if origin not in allowed_origins:
                logger.warning(f"Origin blocked for key {api_key.name}: {origin}")
                return False, None, f"Origin {origin} not allowed"
        
        # Update last used timestamp
        api_key.last_used = datetime.utcnow()
        api_key.requests_count += 1
        await db.commit()
        
        logger.debug(f"API key validated: {api_key.name}")
        return True, api_key, "Valid"
    
    @staticmethod
    async def revoke_key(db, key_id: str, revoked_by: str):
        """Revoke an API key (non-destructive)"""
        api_key = await db.query(APIKey).filter(APIKey.id == key_id).first()
        if api_key:
            api_key.is_active = False
            api_key.revoked_at = datetime.utcnow()
            api_key.revoked_by = revoked_by
            await db.commit()
            logger.info(f"API key revoked: {api_key.name}")
    
    @staticmethod
    async def rotate_key(db, old_key_id: str) -> Tuple[str, str]:
        """
        Rotate an API key (generate new, old becomes inactive)
        
        Returns:
            Tuple of (new_readable_key, new_key_hash)
        """
        old_key = await db.query(APIKey).filter(APIKey.id == old_key_id).first()
        if not old_key:
            raise ValueError("Key not found")
        
        # Generate new key
        new_key, new_hash = APIKeyManager.generate_key()
        
        # Create new record with same metadata
        new_api_key = APIKey(
            id=f"key_{secrets.token_hex(8)}",
            key_hash=new_hash,
            name=f"{old_key.name} (rotated)",
            created_by=old_key.created_by,
            scopes=old_key.scopes,
            ip_whitelist=old_key.ip_whitelist,
            allowed_origins=old_key.allowed_origins,
            rate_limit=old_key.rate_limit,
            last_rotated=datetime.utcnow()
        )
        db.add(new_api_key)
        
        # Deactivate old key
        old_key.is_active = False
        old_key.rotation_required = False
        
        await db.commit()
        logger.info(f"API key rotated: {old_key.name}")
        
        return new_key, new_hash
    
    @staticmethod
    def has_scope(api_key: APIKey, required_scope: str) -> bool:
        """Check if API key has required scope"""
        if not api_key.scopes:
            return False
        
        scopes = [s.strip() for s in api_key.scopes.split(",")]
        
        # Support wildcard scopes: "api.*" matches "api.read", "api.write"
        for scope in scopes:
            if scope == required_scope:
                return True
            if scope.endswith("*") and required_scope.startswith(scope[:-1]):
                return True
        
        return False

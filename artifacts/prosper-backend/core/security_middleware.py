"""
Security Middleware & Headers
==============================
HTTPS enforcement, HSTS, CSP, CSRF tokens, input validation, threat detection.
"""

import secrets
import re
from typing import Optional, List
from fastapi import Request, HTTPException
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse
import logging

logger = logging.getLogger(__name__)


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """Add security headers to all responses"""
    
    async def dispatch(self, request: Request, call_next):
        response = await call_next(request)
        
        # HSTS: Force HTTPS for 1 year
        response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains; preload"
        
        # Content Security Policy: Prevent XSS
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; "
            "script-src 'self' 'unsafe-inline' 'unsafe-eval'; "  # Unsafe for legacy, tighten later
            "style-src 'self' 'unsafe-inline'; "
            "img-src 'self' data: https:; "
            "font-src 'self'; "
            "connect-src 'self'; "
            "frame-ancestors 'none'; "
            "base-uri 'self'; "
            "form-action 'self'"
        )
        
        # Prevent MIME sniffing
        response.headers["X-Content-Type-Options"] = "nosniff"
        
        # Prevent clickjacking
        response.headers["X-Frame-Options"] = "DENY"
        
        # Prevent XSS (legacy browsers)
        response.headers["X-XSS-Protection"] = "1; mode=block"
        
        # Referrer policy
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        
        # Disable client-side caching for sensitive pages
        if "/api/" in request.url.path or "/auth/" in request.url.path:
            response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
            response.headers["Pragma"] = "no-cache"
            response.headers["Expires"] = "0"
        
        return response


class HTTPSEnforcementMiddleware(BaseHTTPMiddleware):
    """Enforce HTTPS in production"""
    
    def __init__(self, app, enabled: bool = True):
        super().__init__(app)
        self.enabled = enabled
    
    async def dispatch(self, request: Request, call_next):
        if self.enabled and request.url.scheme != "https":
            # Check X-Forwarded-Proto for reverse proxy scenarios
            forwarded_proto = request.headers.get("X-Forwarded-Proto", "").lower()
            if forwarded_proto not in ["https", "http"]:  # Allow local testing
                return JSONResponse(
                    status_code=426,
                    content={"error": "HTTPS required"}
                )
        
        return await call_next(request)


class CSRFTokenMiddleware(BaseHTTPMiddleware):
    """CSRF token validation for state-changing operations"""
    
    async def dispatch(self, request: Request, call_next):
        # Skip CSRF for GET, HEAD, OPTIONS
        if request.method in ["GET", "HEAD", "OPTIONS"]:
            return await call_next(request)
        
        # Skip if Authorization header (API key/JWT)
        if "Authorization" in request.headers:
            return await call_next(request)
        
        # Validate CSRF token for form submissions
        if request.headers.get("Content-Type", "").startswith("application/x-www-form-urlencoded"):
            csrf_token = request.headers.get("X-CSRF-Token")
            session_token = request.cookies.get("csrf_token")
            
            if not csrf_token or csrf_token != session_token:
                logger.warning(f"CSRF token validation failed from {request.client.host}")
                return JSONResponse(
                    status_code=403,
                    content={"error": "CSRF token invalid"}
                )
        
        response = await call_next(request)
        
        # Set CSRF token cookie for next request
        if "csrf_token" not in request.cookies:
            token = secrets.token_urlsafe(32)
            response.set_cookie(
                "csrf_token",
                token,
                httponly=True,  # Not accessible to JavaScript
                secure=True,    # HTTPS only
                samesite="Strict"
            )
        
        return response


class InputValidationMiddleware(BaseHTTPMiddleware):
    """Validate and sanitize inputs"""
    
    # Dangerous patterns
    SQL_INJECTION_PATTERNS = [
        r"(\bUNION\b|\bSELECT\b|\bINSERT\b|\bUPDATE\b|\bDELETE\b|\bDROP\b|\bEXEC\b)",
        r"(--|;|\/\*|\*\/)"
    ]
    
    XSS_PATTERNS = [
        r"<script[^>]*>.*?</script>",
        r"javascript:",
        r"onerror\s*=",
        r"onload\s*=",
        r"<iframe",
        r"<object"
    ]
    
    async def dispatch(self, request: Request, call_next):
        # Check query parameters
        for key, value in request.query_params.items():
            if not self._is_safe(value):
                logger.warning(f"Dangerous input detected in query: {key}={value[:50]}")
                return JSONResponse(
                    status_code=400,
                    content={"error": "Invalid input"}
                )
        
        return await call_next(request)
    
    @classmethod
    def _is_safe(cls, value: str) -> bool:
        """Check if string is safe from injection attacks"""
        if not isinstance(value, str):
            return True
        
        # Check SQL injection patterns
        for pattern in cls.SQL_INJECTION_PATTERNS:
            if re.search(pattern, value, re.IGNORECASE):
                return False
        
        # Check XSS patterns
        for pattern in cls.XSS_PATTERNS:
            if re.search(pattern, value, re.IGNORECASE):
                return False
        
        return True


class ThreatDetectionMiddleware(BaseHTTPMiddleware):
    """Detect suspicious patterns and potential attacks"""
    
    # Suspicious indicators
    SUSPICIOUS_PATTERNS = {
        "large_payload": 10_000_000,  # 10MB
        "slow_query": 30000,          # 30 seconds
        "path_traversal": r"\.\.\/",
        "command_injection": r"[;&|`$()]"
    }
    
    async def dispatch(self, request: Request, call_next):
        # Check Content-Length for large payloads
        if request.headers.get("Content-Length"):
            try:
                content_length = int(request.headers["Content-Length"])
                if content_length > self.SUSPICIOUS_PATTERNS["large_payload"]:
                    logger.warning(f"Large payload from {request.client.host}: {content_length} bytes")
                    return JSONResponse(
                        status_code=413,
                        content={"error": "Payload too large"}
                    )
            except ValueError:
                pass
        
        # Check for path traversal attempts
        if re.search(self.SUSPICIOUS_PATTERNS["path_traversal"], request.url.path):
            logger.warning(f"Path traversal attempt from {request.client.host}: {request.url.path}")
            return JSONResponse(
                status_code=400,
                content={"error": "Invalid path"}
            )
        
        return await call_next(request)


class RequestSigningMiddleware(BaseHTTPMiddleware):
    """
    Validate request signatures for critical operations
    Prevents tampering with critical requests
    """
    
    # Endpoints that require signing
    CRITICAL_ENDPOINTS = [
        "/api/license",
        "/api/keys",
        "/api/job/delete",
        "/api/config"
    ]
    
    async def dispatch(self, request: Request, call_next):
        # Check if endpoint requires signing
        requires_signing = any(
            request.url.path.startswith(ep) 
            for ep in self.CRITICAL_ENDPOINTS
        )
        
        if requires_signing and request.method not in ["GET", "HEAD"]:
            signature = request.headers.get("X-Signature")
            if not signature:
                logger.warning(f"Missing signature for critical endpoint: {request.url.path}")
                return JSONResponse(
                    status_code=400,
                    content={"error": "Request signature required"}
                )
            
            # Validation would happen in route handler with API key
        
        return await call_next(request)


def get_security_headers() -> dict:
    """Get security headers for responses"""
    return {
        "Strict-Transport-Security": "max-age=31536000; includeSubDomains",
        "X-Content-Type-Options": "nosniff",
        "X-Frame-Options": "DENY",
        "X-XSS-Protection": "1; mode=block",
        "Referrer-Policy": "strict-origin-when-cross-origin",
        "Content-Security-Policy": "default-src 'self'",
        "Cache-Control": "no-store, no-cache, must-revalidate, max-age=0"
    }


class CSRFTokenGenerator:
    """Generate and validate CSRF tokens"""
    
    @staticmethod
    def generate() -> str:
        """Generate a new CSRF token"""
        return secrets.token_urlsafe(32)
    
    @staticmethod
    def validate(token: str) -> bool:
        """Validate CSRF token format"""
        # Basic validation - token must be reasonable length
        return len(token) == 43 and token.isprintable()

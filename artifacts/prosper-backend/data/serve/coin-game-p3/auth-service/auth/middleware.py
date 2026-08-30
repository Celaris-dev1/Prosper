import time
import uuid
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response

class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Content-Security-Policy"] = "default-src 'self'"
        response.headers["X-XSS-Protection"] = "1; mode=block"
        response.headers["Referrer-Policy"] = "no-referrer"
        # Add request ID for tracing
        request_id = request.headers.get("X-Request-ID", str(uuid.uuid4()))
        response.headers["X-Request-ID"] = request_id
        return response

class InputSanitizationMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        # Sanitize query parameters and path params (body sanitization is done per-route)
        # We'll implement a manual sanitization of query params.
        sanitized_query = {}
        for key, value in request.query_params.items():
            # Basic sanitization: strip control characters and limit length
            clean = ''.join(c for c in value if ord(c) >= 32 and c != '<' and c != '>')
            sanitized_query[key] = clean[:1024]
        # We cannot modify request.query_params directly, so we'll attach to state
        request.state.sanitized_query = sanitized_query
        response = await call_next(request)
        return response
"""
Rate limiting per user/API key
"""
from fastapi import HTTPException, status
from datetime import datetime, timedelta
from typing import Dict
import asyncio

# Rate limit config
RATE_LIMITS = {
    "free": 100,      # jobs/hour
    "pro": 1000,      # jobs/hour
    "enterprise": 10000
}

# In-memory rate limit store
_rate_limits: Dict[str, list] = {}


class RateLimiter:
    """Simple token bucket rate limiter"""
    
    def __init__(self, max_requests: int, time_window_seconds: int = 3600):
        self.max_requests = max_requests
        self.time_window = timedelta(seconds=time_window_seconds)
        self.requests: Dict[str, list] = {}
    
    async def check_limit(self, user_id: str) -> bool:
        """Check if user exceeded rate limit"""
        now = datetime.utcnow()
        
        if user_id not in self.requests:
            self.requests[user_id] = []
        
        # Remove old requests outside time window
        self.requests[user_id] = [
            req_time for req_time in self.requests[user_id]
            if now - req_time < self.time_window
        ]
        
        # Check if limit exceeded
        if len(self.requests[user_id]) >= self.max_requests:
            return False
        
        # Record request
        self.requests[user_id].append(now)
        return True
    
    def get_remaining(self, user_id: str) -> int:
        """Get remaining requests for user"""
        if user_id not in self.requests:
            return self.max_requests
        
        now = datetime.utcnow()
        # Clean old requests
        self.requests[user_id] = [
            req_time for req_time in self.requests[user_id]
            if now - req_time < self.time_window
        ]
        
        return max(0, self.max_requests - len(self.requests[user_id]))
    
    def get_reset_time(self, user_id: str) -> datetime:
        """Get when rate limit resets"""
        if user_id not in self.requests or not self.requests[user_id]:
            return datetime.utcnow()
        
        oldest_request = min(self.requests[user_id])
        return oldest_request + self.time_window


class RateLimitMiddleware:
    """Middleware to enforce rate limits"""
    
    def __init__(self, app, limiter: RateLimiter = None):
        self.app = app
        self.limiter = limiter or RateLimiter(100, 3600)  # 100 req/hour default
    
    async def __call__(self, scope, receive, send):
        if scope["type"] == "http":
            # Extract user from request
            user_id = await self._extract_user(scope)
            
            # Skip rate limiting for health checks and public endpoints
            if scope["path"] in ["/health", "/health/llm"]:
                return await self.app(scope, receive, send)
            
            # Check rate limit
            allowed = await self.limiter.check_limit(user_id)
            
            if not allowed:
                # Send rate limit response
                await send({
                    "type": "http.response.start",
                    "status": 429,
                    "headers": [
                        [b"content-type", b"application/json"],
                        [b"retry-after", b"3600"]
                    ],
                })
                
                import json
                body = json.dumps({
                    "error": "Rate limit exceeded",
                    "retry_after_seconds": 3600
                }).encode()
                
                await send({
                    "type": "http.response.body",
                    "body": body,
                })
                return
            
            # Add rate limit headers
            async def send_with_headers(message):
                if message["type"] == "http.response.start":
                    headers = list(message.get("headers", []))
                    headers.append([b"x-ratelimit-remaining", str(self.limiter.get_remaining(user_id)).encode()])
                    headers.append([b"x-ratelimit-limit", str(self.limiter.max_requests).encode()])
                    message["headers"] = headers
                
                await send(message)
            
            return await self.app(scope, receive, send_with_headers)
        
        return await self.app(scope, receive, send)
    
    async def _extract_user(self, scope):
        """Extract user ID from request"""
        # Try to get from headers
        headers = dict(scope.get("headers", []))
        
        if b"x-api-key" in headers:
            return f"api_{headers[b'x-api-key'].decode()[:20]}"
        
        if b"authorization" in headers:
            auth = headers[b"authorization"].decode()
            if auth.startswith("Bearer "):
                token = auth[7:]
                return f"jwt_{token[:20]}"
        
        # Default
        return scope.get("client", ["unknown"])[0]


# Per-role limiters
limiters = {
    "free": RateLimiter(100, 3600),      # 100 jobs/hour
    "pro": RateLimiter(1000, 3600),      # 1000 jobs/hour
    "enterprise": RateLimiter(10000, 3600)  # 10k jobs/hour
}


async def check_rate_limit(user_id: str, role: str = "free") -> Dict:
    """
    Check rate limit for user
    Returns: {allowed, remaining, reset_time}
    """
    limiter = limiters.get(role, limiters["free"])
    allowed = await limiter.check_limit(user_id)
    remaining = limiter.get_remaining(user_id)
    reset_time = limiter.get_reset_time(user_id)
    
    return {
        "allowed": allowed,
        "remaining": remaining,
        "limit": limiter.max_requests,
        "reset_time": reset_time.isoformat()
    }

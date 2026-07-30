"""
Enhanced Rate Limiting System
==============================
Token bucket rate limiter with per-user, per-IP, and adaptive limits.
Prevents abuse and DoS attacks.
"""

import redis.asyncio as redis
from typing import Tuple, Dict, Optional
import logging

logger = logging.getLogger(__name__)


class RateLimiter:
    """Token bucket rate limiter with sliding window"""
    
    def __init__(self, redis_client: redis.Redis, prefix: str = "ratelimit"):
        self.redis = redis_client
        self.prefix = prefix
    
    async def is_allowed(
        self,
        identifier: str,  # user_id, api_key, or IP address
        limit: int = 100,
        window: int = 3600  # 1 hour default
    ) -> Tuple[bool, Dict]:
        """
        Check if request is allowed under rate limit
        
        Args:
            identifier: Unique identifier (user_id, IP, API key)
            limit: Max requests per window
            window: Time window in seconds
        
        Returns:
            Tuple of (allowed: bool, details: dict)
        """
        key = f"{self.prefix}:{identifier}"
        
        try:
            # Increment counter
            current = await self.redis.incr(key)
            
            # Set expiry on first request
            if current == 1:
                await self.redis.expire(key, window)
            
            remaining = max(0, limit - current)
            ttl = await self.redis.ttl(key)
            
            allowed = current <= limit
            
            details = {
                "identifier": identifier,
                "limit": limit,
                "current": current,
                "remaining": remaining,
                "reset_in_seconds": ttl if ttl > 0 else window,
                "exceeded": current > limit,
                "window_seconds": window
            }
            
            if not allowed:
                logger.warning(f"Rate limit exceeded for {identifier}: {current}/{limit}")
            
            return allowed, details
        
        except Exception as e:
            logger.error(f"Rate limiter error for {identifier}: {e}")
            # Fail open - allow request if Redis fails
            return True, {"error": str(e), "limit": limit}
    
    async def reset(self, identifier: str):
        """Reset rate limit for identifier"""
        key = f"{self.prefix}:{identifier}"
        await self.redis.delete(key)
        logger.info(f"Rate limit reset for {identifier}")
    
    async def get_status(self, identifier: str) -> Optional[Dict]:
        """Get current rate limit status"""
        key = f"{self.prefix}:{identifier}"
        current = await self.redis.get(key)
        ttl = await self.redis.ttl(key)
        
        if current is None:
            return None
        
        return {
            "identifier": identifier,
            "current": int(current),
            "reset_in_seconds": ttl
        }


class AdaptiveRateLimiter:
    """Rate limiter that adjusts limits based on endpoint cost"""
    
    # Default limits per endpoint category
    DEFAULT_LIMITS = {
        "/api/llm": 50,           # Expensive LLM calls
        "/api/search": 200,       # Less expensive
        "/api/health": 1000,      # Free operations
        "/api/job": 100,          # Medium cost
        "/api/default": 500       # Fallback
    }
    
    def __init__(self, redis_client: redis.Redis):
        self.redis = redis_client
        self.limiter = RateLimiter(redis_client)
    
    def get_limit_for_path(self, path: str) -> int:
        """Determine rate limit based on endpoint"""
        for pattern, limit in self.DEFAULT_LIMITS.items():
            if pattern in path:
                return limit
        return self.DEFAULT_LIMITS["/api/default"]
    
    async def check(
        self,
        identifier: str,
        path: str,
        user_tier: str = "free"  # free, pro, enterprise
    ) -> Tuple[bool, Dict]:
        """
        Check rate limit with user tier consideration
        
        Args:
            identifier: User ID or IP
            path: API endpoint path
            user_tier: User subscription tier
        
        Returns:
            Tuple of (allowed, details)
        """
        # Tier multiplier
        tier_multiplier = {
            "free": 1.0,
            "pro": 5.0,
            "enterprise": 100.0
        }
        
        base_limit = self.get_limit_for_path(path)
        adjusted_limit = int(base_limit * tier_multiplier.get(user_tier, 1.0))
        
        return await self.limiter.is_allowed(
            identifier=identifier,
            limit=adjusted_limit,
            window=3600
        )


class BurstLimiter:
    """Separate limiter for burst protection (per-minute limit)"""
    
    def __init__(self, redis_client: redis.Redis):
        self.redis = redis_client
    
    async def check_burst(
        self,
        identifier: str,
        max_per_minute: int = 10
    ) -> Tuple[bool, Dict]:
        """
        Check if burst limit exceeded (1-minute window)
        
        Args:
            identifier: User ID or IP
            max_per_minute: Max requests per minute
        
        Returns:
            Tuple of (allowed, details)
        """
        limiter = RateLimiter(self.redis, prefix="burst_limit")
        return await limiter.is_allowed(
            identifier=identifier,
            limit=max_per_minute,
            window=60
        )

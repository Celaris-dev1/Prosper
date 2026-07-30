"""
Graceful Degradation System
Handles failures gracefully with fallbacks when LLM APIs or services fail.
"""

import os
import logging
from typing import Optional, Dict, Any, Callable, List
from functools import wraps
from datetime import datetime, timedelta
import asyncio

logger = logging.getLogger(__name__)

FALLBACK_ENABLED = os.getenv("FALLBACK_ENABLED", "true").lower() == "true"
FALLBACK_CACHE_TTL = int(os.getenv("FALLBACK_CACHE_TTL", "3600"))  # 1 hour


class FallbackCache:
    """Simple in-memory cache for fallback responses."""

    def __init__(self):
        self._cache: Dict[str, tuple] = {}  # (value, expiry_time)

    def get(self, key: str) -> Optional[Any]:
        """Get cached value if not expired."""
        if key not in self._cache:
            return None

        value, expiry = self._cache[key]
        if datetime.now() > expiry:
            del self._cache[key]
            return None

        logger.debug(f"✓ Cache hit for {key}")
        return value

    def set(self, key: str, value: Any, ttl_seconds: int = FALLBACK_CACHE_TTL):
        """Cache value with TTL."""
        expiry = datetime.now() + timedelta(seconds=ttl_seconds)
        self._cache[key] = (value, expiry)
        logger.debug(f"✓ Cached {key} for {ttl_seconds}s")

    def clear(self):
        """Clear all cache."""
        self._cache.clear()


fallback_cache = FallbackCache()


class ModelFallbackChain:
    """Try multiple models in sequence until one works."""

    def __init__(self, models: List[Dict[str, Any]]):
        """
        models: List of model configs
        Example:
            [
                {"name": "claude-3-5-sonnet", "provider": "anthropic"},
                {"name": "gpt-4-turbo", "provider": "openai"},
                {"name": "gpt-3.5-turbo", "provider": "openai"},
                {"name": "local-7b", "provider": "local"},
            ]
        """
        self.models = models
        self.attempted = {}

    async def call(
        self,
        prompt: str,
        provider_keys: Dict[str, str],
        **kwargs
    ) -> Optional[Dict[str, Any]]:
        """Try each model until one succeeds."""
        for model_config in self.models:
            model_name = model_config["name"]
            provider = model_config["provider"]

            # Skip if recently failed
            if self._is_recently_failed(model_name):
                logger.debug(f"⏭ Skipping {model_name} (recent failure)")
                continue

            try:
                logger.info(f"🔄 Attempting {model_name}...")
                result = await self._call_model(
                    model_config,
                    prompt,
                    provider_keys,
                    **kwargs
                )

                if result:
                    logger.info(f"✅ {model_name} succeeded")
                    self.attempted[model_name] = {"status": "success", "time": datetime.now()}
                    return {
                        "output": result,
                        "model": model_name,
                        "provider": provider,
                        "fallback": False,
                    }

            except Exception as e:
                logger.warning(f"❌ {model_name} failed: {e}")
                self.attempted[model_name] = {"status": "failed", "time": datetime.now(), "error": str(e)}
                continue

        # All models failed
        logger.error("❌ All models failed, returning degraded response")
        return {
            "output": "All AI models are currently unavailable. Please try again in a few minutes.",
            "model": "none",
            "provider": "degraded",
            "fallback": True,
            "status": "degraded",
        }

    async def _call_model(
        self,
        model_config: Dict,
        prompt: str,
        provider_keys: Dict[str, str],
        **kwargs
    ) -> Optional[str]:
        """Call a specific model."""
        from core.llm_provider import call_llm

        return await call_llm(
            model=model_config["name"],
            provider=model_config["provider"],
            prompt=prompt,
            api_keys=provider_keys,
            **kwargs
        )

    def _is_recently_failed(self, model_name: str, threshold_seconds: int = 300) -> bool:
        """Check if model recently failed (within threshold)."""
        if model_name not in self.attempted:
            return False

        last_attempt = self.attempted[model_name].get("time")
        if not last_attempt:
            return False

        if self.attempted[model_name].get("status") == "failed":
            age = (datetime.now() - last_attempt).total_seconds()
            return age < threshold_seconds

        return False


def with_fallback(cache_key_fn: Optional[Callable] = None, ttl: int = FALLBACK_CACHE_TTL):
    """
    Decorator for operations that should have cached fallback.
    
    Usage:
        @with_fallback(cache_key_fn=lambda req: f"game:{req.prompt[:20]}")
        async def generate_game(request):
            return await llm.generate(request.prompt)
    """
    def decorator(func):
        @wraps(func)
        async def async_wrapper(*args, **kwargs):
            # Generate cache key
            cache_key = None
            if cache_key_fn:
                try:
                    # Try to extract request from args/kwargs
                    request = args[0] if args else kwargs.get("request")
                    cache_key = cache_key_fn(request) if request else None
                except Exception as e:
                    logger.debug(f"Could not generate cache key: {e}")

            # Try normal execution
            try:
                result = await func(*args, **kwargs)
                if cache_key:
                    fallback_cache.set(cache_key, result, ttl)
                return result

            except Exception as e:
                logger.warning(f"Function failed: {e}, checking cache...")

                # Try fallback
                if cache_key:
                    cached_result = fallback_cache.get(cache_key)
                    if cached_result:
                        logger.info(f"✓ Using cached result for {cache_key}")
                        return {
                            "data": cached_result,
                            "cached": True,
                            "status": "degraded",
                            "message": "Service temporarily unavailable, showing cached result",
                        }

                # No cache, return degraded response
                logger.error(f"No cache available, returning degraded response")
                return {
                    "data": None,
                    "cached": False,
                    "status": "unavailable",
                    "message": "Service unavailable. Please try again later.",
                    "error": str(e),
                }

        @wraps(func)
        def sync_wrapper(*args, **kwargs):
            # For sync functions, just try once (no fallback)
            try:
                return func(*args, **kwargs)
            except Exception as e:
                logger.error(f"Sync function failed: {e}")
                raise

        import asyncio
        if asyncio.iscoroutinefunction(func):
            return async_wrapper
        return sync_wrapper

    return decorator


async def health_check(services: List[str]) -> Dict[str, bool]:
    """Check health of critical services."""
    health = {}

    # Check database
    if "database" in services:
        try:
            from core.db_pool import SessionLocal
            db = SessionLocal()
            db.execute("SELECT 1")
            db.close()
            health["database"] = True
        except Exception as e:
            logger.error(f"Database health check failed: {e}")
            health["database"] = False

    # Check vector store
    if "vector_store" in services:
        try:
            from memory.vector_store import LocalVectorStore
            vs = LocalVectorStore()
            health["vector_store"] = vs.index is not None
        except Exception as e:
            logger.error(f"Vector store health check failed: {e}")
            health["vector_store"] = False

    # Check graph store
    if "graph_store" in services:
        try:
            from memory.graph_store import LocalGraphStore
            gs = LocalGraphStore()
            health["graph_store"] = gs.graph is not None
        except Exception as e:
            logger.error(f"Graph store health check failed: {e}")
            health["graph_store"] = False

    return health


__all__ = [
    "FallbackCache",
    "ModelFallbackChain",
    "with_fallback",
    "health_check",
    "fallback_cache",
]

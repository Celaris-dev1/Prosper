"""
Distributed Lock System for Multi-Instance Coordination
========================================================
Prevents race conditions across multiple Prosper instances using Redis-based locks
and consistent hashing for stateful operations.
"""

import hashlib
import asyncio
from typing import Optional, List
from datetime import datetime, timedelta
import redis.asyncio as redis
import logging

logger = logging.getLogger(__name__)


class DistributedLock:
    """Redis-based distributed lock for multi-instance coordination"""
    
    def __init__(self, redis_client: redis.Redis, key: str, ttl: int = 30):
        """
        Initialize distributed lock
        
        Args:
            redis_client: Redis async client
            key: Lock key (e.g., "job:123", "license:update")
            ttl: Time to live in seconds (prevents deadlocks)
        """
        self.redis = redis_client
        self.key = f"lock:{key}"
        self.ttl = ttl
        self.acquired = False
    
    async def acquire(self, timeout: float = 5.0) -> bool:
        """
        Attempt to acquire lock with timeout
        
        Args:
            timeout: Max time to wait for lock (seconds)
        
        Returns:
            True if acquired, False if timeout
        """
        start = datetime.utcnow()
        while (datetime.utcnow() - start).total_seconds() < timeout:
            # Try to set key only if it doesn't exist
            acquired = await self.redis.set(
                self.key, 
                "1", 
                ex=self.ttl, 
                nx=True
            )
            
            if acquired:
                self.acquired = True
                logger.debug(f"Lock acquired: {self.key}")
                return True
            
            # Exponential backoff: 10ms, 20ms, 40ms...
            await asyncio.sleep(0.01 * (2 ** min(4, int((datetime.utcnow() - start).total_seconds()))))
        
        logger.warning(f"Lock timeout: {self.key}")
        return False
    
    async def release(self):
        """Release the lock"""
        if self.acquired:
            await self.redis.delete(self.key)
            self.acquired = False
            logger.debug(f"Lock released: {self.key}")
    
    async def __aenter__(self):
        """Context manager support"""
        await self.acquire()
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Context manager cleanup"""
        await self.release()


class ConsistentHash:
    """Consistent hashing for routing requests to specific instances"""
    
    def __init__(self, instances: List[str], virtual_nodes: int = 160):
        """
        Initialize consistent hash ring
        
        Args:
            instances: List of instance IDs (e.g., ["instance-1", "instance-2"])
            virtual_nodes: Virtual nodes per instance (better distribution)
        """
        self.instances = sorted(instances)
        self.virtual_nodes = virtual_nodes
        self.ring = {}
        self._build_ring()
    
    def _build_ring(self):
        """Build hash ring"""
        self.ring.clear()
        for instance in self.instances:
            for i in range(self.virtual_nodes):
                key = hashlib.md5(f"{instance}:{i}".encode()).hexdigest()
                self.ring[key] = instance
    
    def get_instance(self, key: str) -> str:
        """
        Get instance for a given key using consistent hashing
        
        Args:
            key: Key to hash (e.g., job ID, user ID)
        
        Returns:
            Instance ID that should handle this key
        """
        if not self.ring:
            raise ValueError("No instances available")
        
        sorted_keys = sorted(self.ring.keys())
        hash_key = hashlib.md5(key.encode()).hexdigest()
        
        # Find first key >= hash_key
        for ring_key in sorted_keys:
            if hash_key <= ring_key:
                return self.ring[ring_key]
        
        # Wrap around to first
        return self.ring[sorted_keys[0]]
    
    def add_instance(self, instance: str):
        """Add instance to ring"""
        if instance not in self.instances:
            self.instances.append(self.instances.sort())
            self._build_ring()
    
    def remove_instance(self, instance: str):
        """Remove instance from ring"""
        if instance in self.instances:
            self.instances.remove(instance)
            self._build_ring()


class DistributedCache:
    """Distributed cache with TTL for multi-instance setups"""
    
    def __init__(self, redis_client: redis.Redis, prefix: str = "cache"):
        self.redis = redis_client
        self.prefix = prefix
    
    async def set(self, key: str, value: str, ttl: int = 3600):
        """Set cached value"""
        cache_key = f"{self.prefix}:{key}"
        await self.redis.setex(cache_key, ttl, value)
    
    async def get(self, key: str) -> Optional[str]:
        """Get cached value"""
        cache_key = f"{self.prefix}:{key}"
        return await self.redis.get(cache_key)
    
    async def delete(self, key: str):
        """Delete cached value"""
        cache_key = f"{self.prefix}:{key}"
        await self.redis.delete(cache_key)
    
    async def invalidate_pattern(self, pattern: str):
        """Invalidate all keys matching pattern"""
        keys = await self.redis.keys(f"{self.prefix}:{pattern}*")
        if keys:
            await self.redis.delete(*keys)

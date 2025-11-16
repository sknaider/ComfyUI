"""
Redis Cache
Distributed caching with Redis
"""
import json
import logging
from typing import Optional, Any
import asyncio

logger = logging.getLogger(__name__)


class RedisCache:
    """
    Redis-based cache implementation

    Features:
    - Key-value storage
    - TTL support
    - Async operations
    - JSON serialization
    """

    def __init__(self, redis_url: str, default_ttl: int = 3600):
        """
        Initialize Redis cache

        Args:
            redis_url: Redis connection URL
            default_ttl: Default TTL in seconds
        """
        self.redis_url = redis_url
        self.default_ttl = default_ttl
        self._client = None

    async def connect(self):
        """Connect to Redis"""
        try:
            import aioredis
            self._client = await aioredis.from_url(
                self.redis_url,
                encoding="utf-8",
                decode_responses=True
            )
            logger.info(f"Connected to Redis")
        except ImportError:
            logger.warning("aioredis not installed. Install with: pip install aioredis")
        except Exception as e:
            logger.error(f"Failed to connect to Redis: {str(e)}")

    async def disconnect(self):
        """Disconnect from Redis"""
        if self._client:
            await self._client.close()
            self._client = None
            logger.info("Disconnected from Redis")

    async def get(self, key: str) -> Optional[Any]:
        """
        Get value from cache

        Args:
            key: Cache key

        Returns:
            Cached value or None
        """
        if not self._client:
            return None

        try:
            value = await self._client.get(key)
            if value:
                return json.loads(value)
            return None
        except Exception as e:
            logger.error(f"Cache get error: {str(e)}")
            return None

    async def set(
        self,
        key: str,
        value: Any,
        ttl: Optional[int] = None
    ) -> bool:
        """
        Set value in cache

        Args:
            key: Cache key
            value: Value to cache
            ttl: Time to live in seconds

        Returns:
            True if successful
        """
        if not self._client:
            return False

        try:
            serialized = json.dumps(value)
            ttl = ttl or self.default_ttl

            await self._client.setex(key, ttl, serialized)
            return True
        except Exception as e:
            logger.error(f"Cache set error: {str(e)}")
            return False

    async def delete(self, key: str) -> bool:
        """
        Delete key from cache

        Args:
            key: Cache key

        Returns:
            True if successful
        """
        if not self._client:
            return False

        try:
            await self._client.delete(key)
            return True
        except Exception as e:
            logger.error(f"Cache delete error: {str(e)}")
            return False

    async def exists(self, key: str) -> bool:
        """
        Check if key exists

        Args:
            key: Cache key

        Returns:
            True if exists
        """
        if not self._client:
            return False

        try:
            return await self._client.exists(key)
        except Exception as e:
            logger.error(f"Cache exists error: {str(e)}")
            return False

    async def clear(self) -> bool:
        """
        Clear all cache entries

        Returns:
            True if successful
        """
        if not self._client:
            return False

        try:
            await self._client.flushdb()
            return True
        except Exception as e:
            logger.error(f"Cache clear error: {str(e)}")
            return False

    async def health_check(self) -> bool:
        """
        Check Redis health

        Returns:
            True if healthy
        """
        if not self._client:
            return False

        try:
            await self._client.ping()
            return True
        except Exception as e:
            logger.error(f"Redis health check failed: {str(e)}")
            return False


# Global cache instance
_global_cache: Optional[RedisCache] = None


def get_cache() -> Optional[RedisCache]:
    """Get global cache instance"""
    return _global_cache


async def init_cache(redis_url: str, default_ttl: int = 3600) -> RedisCache:
    """Initialize global cache"""
    global _global_cache

    _global_cache = RedisCache(redis_url=redis_url, default_ttl=default_ttl)
    await _global_cache.connect()

    return _global_cache

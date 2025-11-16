"""
Enterprise Caching Module
Redis-based distributed caching
"""
from .redis_cache import RedisCache, get_cache

__all__ = ['RedisCache', 'get_cache']

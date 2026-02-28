"""Redis caching utilities."""
import json
import hashlib
from typing import Optional, Callable, Any
from functools import wraps
import redis
from app.config import settings

# Initialize Redis client
try:
    redis_client = redis.from_url(settings.REDIS_URL, decode_responses=True)
    CACHE_ENABLED = True
except Exception:
    redis_client = None
    CACHE_ENABLED = False


def make_cache_key(prefix: str, **kwargs) -> str:
    """
    Create a cache key from prefix and kwargs.
    
    Args:
        prefix: Key prefix
        **kwargs: Key-value pairs to include in key
    
    Returns:
        Cache key string
    """
    # Sort kwargs for consistent keys
    sorted_kwargs = sorted(kwargs.items())
    key_str = f"{prefix}:" + ":".join(f"{k}={v}" for k, v in sorted_kwargs)
    
    # Hash long keys
    if len(key_str) > 200:
        hash_part = hashlib.md5(key_str.encode()).hexdigest()
        return f"{prefix}:hash:{hash_part}"
    
    return key_str


def cache_response(
    prefix: str,
    ttl: int = 300,  # 5 minutes default
    key_builder: Optional[Callable] = None
):
    """
    Decorator to cache API responses in Redis.
    
    Args:
        prefix: Cache key prefix
        ttl: Time to live in seconds
        key_builder: Optional function to build cache key from args
    
    Example:
        @cache_response("players", ttl=60)
        async def get_players(position: str, team: str):
            ...
    """
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        async def wrapper(*args, **kwargs) -> Any:
            if not CACHE_ENABLED:
                return await func(*args, **kwargs)
            
            # Build cache key
            if key_builder:
                cache_key = key_builder(*args, **kwargs)
            else:
                # Use kwargs as key
                cache_key = make_cache_key(prefix, **kwargs)
            
            # Try to get from cache
            try:
                cached = redis_client.get(cache_key)
                if cached:
                    return json.loads(cached)
            except Exception:
                pass
            
            # Execute function
            result = await func(*args, **kwargs)
            
            # Cache result
            try:
                redis_client.setex(
                    cache_key,
                    ttl,
                    json.dumps(result, default=str)  # default=str handles datetime
                )
            except Exception:
                pass
            
            return result
        
        return wrapper
    return decorator


def invalidate_cache(pattern: str):
    """
    Invalidate cache keys matching pattern.
    
    Args:
        pattern: Redis key pattern (e.g., "players:*")
    """
    if not CACHE_ENABLED:
        return
    
    try:
        keys = redis_client.keys(pattern)
        if keys:
            redis_client.delete(*keys)
    except Exception:
        pass


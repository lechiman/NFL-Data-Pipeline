"""Rate limiting middleware using Redis sliding window."""
import time
from typing import Optional, Callable
from fastapi import Request, HTTPException, status
from fastapi.responses import JSONResponse
import redis.asyncio as aioredis

from app.config import settings


class RateLimiter:
    """Redis-based sliding window rate limiter."""
    
    def __init__(
        self,
        redis_client: aioredis.Redis,
        requests_per_window: int = 100,
        window_seconds: int = 60
    ):
        """
        Initialize rate limiter.
        
        Args:
            redis_client: Async Redis client
            requests_per_window: Max requests allowed per window
            window_seconds: Window size in seconds
        """
        self.redis = redis_client
        self.requests_per_window = requests_per_window
        self.window_seconds = window_seconds
    
    async def check_rate_limit(
        self,
        key: str,
        requests_per_window: Optional[int] = None,
        window_seconds: Optional[int] = None
    ) -> tuple[bool, dict]:
        """
        Check if request is within rate limit using sliding window.
        
        Args:
            key: Rate limit key (e.g., "ip:192.168.1.1" or "user:123")
            requests_per_window: Override default request limit
            window_seconds: Override default window size
        
        Returns:
            (allowed, info_dict)
        """
        limit = requests_per_window or self.requests_per_window
        window = window_seconds or self.window_seconds
        
        now = time.time()
        window_start = now - window
        
        # Redis key for this rate limit
        redis_key = f"rate_limit:{key}"
        
        # Use Redis sorted set with timestamps as scores
        pipe = self.redis.pipeline()
        
        # Remove old entries outside the window
        pipe.zremrangebyscore(redis_key, 0, window_start)
        
        # Count requests in current window
        pipe.zcard(redis_key)
        
        # Add current request
        pipe.zadd(redis_key, {str(now): now})
        
        # Set expiry
        pipe.expire(redis_key, window + 10)
        
        results = await pipe.execute()
        
        # Get count before adding current request
        current_count = results[1]
        
        # Check if limit exceeded
        allowed = current_count < limit
        
        # Calculate reset time
        reset_time = int(now + window)
        remaining = max(0, limit - current_count - 1)
        
        info = {
            "limit": limit,
            "remaining": remaining,
            "reset": reset_time,
            "window_seconds": window,
        }
        
        return allowed, info
    
    async def get_rate_limit_info(self, key: str) -> dict:
        """Get current rate limit info without incrementing."""
        limit = self.requests_per_window
        window = self.window_seconds
        
        now = time.time()
        window_start = now - window
        
        redis_key = f"rate_limit:{key}"
        
        # Count requests in current window
        count = await self.redis.zcount(redis_key, window_start, now)
        
        reset_time = int(now + window)
        remaining = max(0, limit - count)
        
        return {
            "limit": limit,
            "remaining": remaining,
            "reset": reset_time,
            "window_seconds": window,
            "current_count": count,
        }


# Global rate limiter instance
_rate_limiter: Optional[RateLimiter] = None


async def get_rate_limiter() -> RateLimiter:
    """Get or create rate limiter instance."""
    global _rate_limiter
    
    if _rate_limiter is None:
        # Create Redis client
        redis_client = aioredis.from_url(
            settings.REDIS_URL,
            encoding="utf-8",
            decode_responses=True
        )
        
        # Create rate limiter
        _rate_limiter = RateLimiter(
            redis_client=redis_client,
            requests_per_window=100,  # Default for anonymous
            window_seconds=60
        )
    
    return _rate_limiter


def get_client_identifier(request: Request) -> str:
    """
    Get unique identifier for client (IP or user ID).
    
    Args:
        request: FastAPI request
    
    Returns:
        Client identifier string
    """
    # Try to get user from request state (set by auth middleware)
    user = getattr(request.state, "user", None)
    if user:
        return f"user:{user.id}"
    
    # Fall back to IP address
    # Check for forwarded IP first (behind proxy)
    forwarded = request.headers.get("X-Forwarded-For")
    if forwarded:
        ip = forwarded.split(",")[0].strip()
    else:
        ip = request.client.host if request.client else "unknown"
    
    return f"ip:{ip}"


def get_rate_limit_for_user(user) -> tuple[int, int]:
    """
    Get rate limit based on user tier.
    
    Args:
        user: User model instance
    
    Returns:
        (requests_per_window, window_seconds)
    """
    if user and user.tier == "pro":
        return 500, 60  # 500 requests per minute
    elif user and user.tier == "enterprise":
        return 2000, 60  # 2000 requests per minute
    else:
        # Free tier or anonymous
        return 100, 60  # 100 requests per minute


async def rate_limit_middleware(request: Request, call_next: Callable):
    """
    Rate limiting middleware.
    
    Applies sliding window rate limiting per IP or user.
    """
    # Skip rate limiting for health checks
    if request.url.path in ["/health", "/", "/docs", "/redoc", "/openapi.json"]:
        return await call_next(request)
    
    # Get rate limiter
    limiter = await get_rate_limiter()
    
    # Get client identifier
    client_id = get_client_identifier(request)
    
    # Get rate limit based on user tier
    user = getattr(request.state, "user", None)
    requests_limit, window = get_rate_limit_for_user(user)
    
    # Check rate limit
    allowed, info = await limiter.check_rate_limit(
        key=client_id,
        requests_per_window=requests_limit,
        window_seconds=window
    )
    
    if not allowed:
        return JSONResponse(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            content={
                "error": "Rate limit exceeded",
                "limit": info["limit"],
                "remaining": info["remaining"],
                "reset": info["reset"],
                "retry_after": window,
            },
            headers={
                "X-RateLimit-Limit": str(info["limit"]),
                "X-RateLimit-Remaining": str(info["remaining"]),
                "X-RateLimit-Reset": str(info["reset"]),
                "Retry-After": str(window),
            }
        )
    
    # Add rate limit headers to response
    response = await call_next(request)
    
    response.headers["X-RateLimit-Limit"] = str(info["limit"])
    response.headers["X-RateLimit-Remaining"] = str(info["remaining"])
    response.headers["X-RateLimit-Reset"] = str(info["reset"])
    
    return response


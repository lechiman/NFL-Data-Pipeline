"""Rate limiting utilities for polite scraping."""
import time
from collections import deque
from typing import Optional
import redis
from worker.config import Config


class RateLimiter:
    """Rate limiter for API/scraping requests."""
    
    def __init__(
        self,
        requests_per_minute: int = Config.REQUESTS_PER_MINUTE,
        request_delay: float = Config.REQUEST_DELAY,
    ):
        self.requests_per_minute = requests_per_minute
        self.request_delay = request_delay
        self.request_times: deque = deque(maxlen=requests_per_minute)
        self.last_request_time: Optional[float] = None
    
    def wait_if_needed(self):
        """Wait if we've exceeded rate limits."""
        current_time = time.time()
        
        # Enforce minimum delay between requests
        if self.last_request_time:
            time_since_last = current_time - self.last_request_time
            if time_since_last < self.request_delay:
                time.sleep(self.request_delay - time_since_last)
                current_time = time.time()
        
        # Enforce requests per minute limit
        if len(self.request_times) >= self.requests_per_minute:
            oldest_request = self.request_times[0]
            time_window = current_time - oldest_request
            if time_window < 60:
                sleep_time = 60 - time_window
                time.sleep(sleep_time)
                current_time = time.time()
        
        self.request_times.append(current_time)
        self.last_request_time = current_time
    
    def backoff(self, attempt: int) -> float:
        """Calculate exponential backoff delay."""
        delay = min(
            self.request_delay * (Config.BACKOFF_MULTIPLIER ** attempt),
            Config.MAX_BACKOFF
        )
        return delay


class RedisRateLimiter:
    """Distributed rate limiter using Redis."""
    
    def __init__(self, redis_url: str = Config.REDIS_URL):
        try:
            self.redis_client = redis.from_url(redis_url)
            self.enabled = True
        except Exception:
            self.enabled = False
            self.fallback = RateLimiter()
    
    def wait_if_needed(self, key: str = "global"):
        """Wait if rate limit exceeded (distributed)."""
        if not self.enabled:
            self.fallback.wait_if_needed()
            return
        
        rate_key = f"rate_limit:{key}"
        current_time = time.time()
        
        # Sliding window counter
        pipeline = self.redis_client.pipeline()
        pipeline.zadd(rate_key, {str(current_time): current_time})
        pipeline.zremrangebyscore(rate_key, 0, current_time - 60)
        pipeline.zcard(rate_key)
        pipeline.expire(rate_key, 60)
        results = pipeline.execute()
        
        request_count = results[2]
        
        if request_count > Config.REQUESTS_PER_MINUTE:
            # Wait until we can make another request
            sleep_time = 60 / Config.REQUESTS_PER_MINUTE
            time.sleep(sleep_time)
        else:
            time.sleep(Config.REQUEST_DELAY)


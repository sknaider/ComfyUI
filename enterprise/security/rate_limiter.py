"""
Rate Limiter
Token bucket and sliding window rate limiting
"""
import time
import logging
from typing import Dict, Optional, Tuple
from collections import deque
from dataclasses import dataclass, field

logger = logging.getLogger(__name__)


class RateLimitExceeded(Exception):
    """Rate limit exceeded error"""
    def __init__(self, identifier: str, retry_after: float):
        self.identifier = identifier
        self.retry_after = retry_after
        super().__init__(
            f"Rate limit exceeded for {identifier}. "
            f"Retry after {retry_after:.1f} seconds"
        )


@dataclass
class TokenBucket:
    """Token bucket for rate limiting"""
    capacity: int
    tokens: float
    refill_rate: float  # tokens per second
    last_refill: float = field(default_factory=time.time)

    def consume(self, tokens: int = 1) -> bool:
        """
        Try to consume tokens

        Args:
            tokens: Number of tokens to consume

        Returns:
            True if tokens consumed successfully
        """
        # Refill bucket
        now = time.time()
        elapsed = now - self.last_refill
        self.tokens = min(
            self.capacity,
            self.tokens + elapsed * self.refill_rate
        )
        self.last_refill = now

        # Try to consume
        if self.tokens >= tokens:
            self.tokens -= tokens
            return True

        return False

    def time_until_available(self, tokens: int = 1) -> float:
        """
        Calculate time until tokens are available

        Args:
            tokens: Number of tokens needed

        Returns:
            Seconds until tokens available
        """
        if self.tokens >= tokens:
            return 0.0

        tokens_needed = tokens - self.tokens
        return tokens_needed / self.refill_rate


@dataclass
class SlidingWindow:
    """Sliding window for rate limiting"""
    window_size: int  # seconds
    max_requests: int
    requests: deque = field(default_factory=deque)

    def add_request(self, timestamp: Optional[float] = None) -> bool:
        """
        Add request to window

        Args:
            timestamp: Request timestamp (defaults to now)

        Returns:
            True if request allowed
        """
        now = timestamp or time.time()

        # Remove old requests outside window
        cutoff = now - self.window_size
        while self.requests and self.requests[0] < cutoff:
            self.requests.popleft()

        # Check limit
        if len(self.requests) >= self.max_requests:
            return False

        # Add request
        self.requests.append(now)
        return True

    def time_until_available(self) -> float:
        """
        Calculate time until next request allowed

        Returns:
            Seconds until available
        """
        if len(self.requests) < self.max_requests:
            return 0.0

        # Time until oldest request expires
        oldest = self.requests[0]
        return (oldest + self.window_size) - time.time()


class RateLimiter:
    """
    Enterprise Rate Limiter

    Features:
    - Token bucket algorithm
    - Sliding window algorithm
    - Per-user/IP rate limiting
    - Multiple rate limit tiers
    - Burst handling
    """

    def __init__(
        self,
        default_rate: int = 60,  # requests per minute
        default_burst: Optional[int] = None,  # burst size
        algorithm: str = "token_bucket"  # "token_bucket" or "sliding_window"
    ):
        """
        Initialize Rate Limiter

        Args:
            default_rate: Default requests per minute
            default_burst: Burst size (defaults to rate)
            algorithm: Rate limiting algorithm
        """
        self.default_rate = default_rate
        self.default_burst = default_burst or default_rate
        self.algorithm = algorithm

        # Storage for rate limit state
        self._buckets: Dict[str, TokenBucket] = {}
        self._windows: Dict[str, SlidingWindow] = {}

        # Rate limit tiers (can be customized per user/key)
        self._custom_limits: Dict[str, Tuple[int, int]] = {}  # identifier -> (rate, burst)

    def set_custom_limit(self, identifier: str, rate: int, burst: Optional[int] = None):
        """
        Set custom rate limit for identifier

        Args:
            identifier: User ID, IP, or API key
            rate: Requests per minute
            burst: Burst size
        """
        self._custom_limits[identifier] = (rate, burst or rate)
        logger.info(f"Set custom rate limit for {identifier}: {rate}/min, burst {burst or rate}")

    def check_rate_limit(
        self,
        identifier: str,
        cost: int = 1
    ) -> Tuple[bool, Optional[float]]:
        """
        Check if request is allowed

        Args:
            identifier: User ID, IP, or API key
            cost: Cost in tokens (default 1)

        Returns:
            Tuple of (allowed, retry_after)
        """
        if self.algorithm == "token_bucket":
            return self._check_token_bucket(identifier, cost)
        else:
            return self._check_sliding_window(identifier)

    def _check_token_bucket(self, identifier: str, cost: int) -> Tuple[bool, Optional[float]]:
        """Check rate limit using token bucket"""
        # Get or create bucket
        if identifier not in self._buckets:
            rate, burst = self._custom_limits.get(
                identifier,
                (self.default_rate, self.default_burst)
            )

            # Convert rate per minute to tokens per second
            refill_rate = rate / 60.0

            self._buckets[identifier] = TokenBucket(
                capacity=burst,
                tokens=burst,
                refill_rate=refill_rate
            )

        bucket = self._buckets[identifier]

        # Try to consume tokens
        if bucket.consume(cost):
            logger.debug(f"Rate limit OK for {identifier} (tokens left: {bucket.tokens:.1f})")
            return True, None
        else:
            retry_after = bucket.time_until_available(cost)
            logger.warning(
                f"Rate limit exceeded for {identifier}, "
                f"retry after {retry_after:.1f}s"
            )
            return False, retry_after

    def _check_sliding_window(self, identifier: str) -> Tuple[bool, Optional[float]]:
        """Check rate limit using sliding window"""
        # Get or create window
        if identifier not in self._windows:
            rate, _ = self._custom_limits.get(
                identifier,
                (self.default_rate, self.default_burst)
            )

            self._windows[identifier] = SlidingWindow(
                window_size=60,  # 1 minute window
                max_requests=rate
            )

        window = self._windows[identifier]

        # Try to add request
        if window.add_request():
            logger.debug(
                f"Rate limit OK for {identifier} "
                f"({len(window.requests)}/{window.max_requests})"
            )
            return True, None
        else:
            retry_after = window.time_until_available()
            logger.warning(
                f"Rate limit exceeded for {identifier}, "
                f"retry after {retry_after:.1f}s"
            )
            return False, retry_after

    def enforce_rate_limit(self, identifier: str, cost: int = 1):
        """
        Enforce rate limit (raises exception if exceeded)

        Args:
            identifier: User ID, IP, or API key
            cost: Cost in tokens

        Raises:
            RateLimitExceeded: If rate limit exceeded
        """
        allowed, retry_after = self.check_rate_limit(identifier, cost)

        if not allowed:
            raise RateLimitExceeded(identifier, retry_after or 0)

    def reset_limit(self, identifier: str):
        """
        Reset rate limit for identifier

        Args:
            identifier: User ID, IP, or API key
        """
        self._buckets.pop(identifier, None)
        self._windows.pop(identifier, None)
        logger.info(f"Reset rate limit for {identifier}")

    def get_limit_status(self, identifier: str) -> Dict:
        """
        Get current rate limit status

        Args:
            identifier: User ID, IP, or API key

        Returns:
            Dictionary with limit status
        """
        if self.algorithm == "token_bucket":
            if identifier in self._buckets:
                bucket = self._buckets[identifier]
                return {
                    "algorithm": "token_bucket",
                    "tokens_available": bucket.tokens,
                    "capacity": bucket.capacity,
                    "refill_rate": bucket.refill_rate * 60,  # Convert to per minute
                    "percentage_available": (bucket.tokens / bucket.capacity) * 100
                }
        else:
            if identifier in self._windows:
                window = self._windows[identifier]
                return {
                    "algorithm": "sliding_window",
                    "requests_made": len(window.requests),
                    "max_requests": window.max_requests,
                    "window_size": window.window_size,
                    "percentage_available": ((window.max_requests - len(window.requests)) / window.max_requests) * 100
                }

        # Not tracked yet
        rate, burst = self._custom_limits.get(
            identifier,
            (self.default_rate, self.default_burst)
        )

        return {
            "algorithm": self.algorithm,
            "rate": rate,
            "burst": burst,
            "percentage_available": 100
        }

    def cleanup_expired(self) -> int:
        """
        Remove expired rate limit entries

        Returns:
            Number of entries removed
        """
        cleaned = 0

        # Clean up token buckets that are full (inactive users)
        full_buckets = [
            identifier for identifier, bucket in self._buckets.items()
            if bucket.tokens >= bucket.capacity
        ]

        for identifier in full_buckets:
            del self._buckets[identifier]
            cleaned += 1

        # Clean up empty sliding windows
        empty_windows = [
            identifier for identifier, window in self._windows.items()
            if len(window.requests) == 0
        ]

        for identifier in empty_windows:
            del self._windows[identifier]
            cleaned += 1

        if cleaned:
            logger.info(f"Cleaned up {cleaned} expired rate limit entries")

        return cleaned

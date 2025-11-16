"""
Rate Limiting Middleware
Request rate limiting for aiohttp
"""
import logging
from aiohttp import web
from typing import Optional
from enterprise.security import RateLimiter, RateLimitExceeded

logger = logging.getLogger(__name__)


class RateLimitMiddleware:
    """
    Rate limiting middleware for aiohttp

    Features:
    - Per-user rate limiting
    - Per-IP rate limiting
    - Custom rate limits
    """

    def __init__(
        self,
        rate_limiter: RateLimiter,
        identify_by: str = "user"  # "user", "ip", or "api_key"
    ):
        """
        Initialize rate limit middleware

        Args:
            rate_limiter: Rate limiter instance
            identify_by: How to identify clients (user, ip, api_key)
        """
        self.rate_limiter = rate_limiter
        self.identify_by = identify_by

    @web.middleware
    async def middleware(self, request: web.Request, handler):
        """Rate limiting middleware"""

        # Get identifier
        identifier = self._get_identifier(request)

        # Check rate limit
        try:
            self.rate_limiter.enforce_rate_limit(identifier)
        except RateLimitExceeded as e:
            # Add rate limit headers
            response = web.json_response(
                {
                    "error": {
                        "code": "RATE_LIMIT_EXCEEDED",
                        "message": str(e),
                        "details": {
                            "retry_after": e.retry_after
                        }
                    }
                },
                status=429
            )
            response.headers["Retry-After"] = str(int(e.retry_after))
            return response

        # Get response
        response = await handler(request)

        # Add rate limit headers
        status = self.rate_limiter.get_limit_status(identifier)
        if status:
            if "tokens_available" in status:
                response.headers["X-RateLimit-Limit"] = str(status["capacity"])
                response.headers["X-RateLimit-Remaining"] = str(int(status["tokens_available"]))
            elif "requests_made" in status:
                response.headers["X-RateLimit-Limit"] = str(status["max_requests"])
                response.headers["X-RateLimit-Remaining"] = str(
                    status["max_requests"] - status["requests_made"]
                )

        return response

    def _get_identifier(self, request: web.Request) -> str:
        """Get client identifier"""

        if self.identify_by == "user":
            user = request.get("user")
            if user:
                return f"user:{user['user_id']}"
            # Fallback to IP
            return f"ip:{request.remote}"

        elif self.identify_by == "api_key":
            user = request.get("user")
            if user and "api_key_id" in user:
                return f"api_key:{user['api_key_id']}"
            # Fallback to IP
            return f"ip:{request.remote}"

        else:  # ip
            return f"ip:{request.remote}"


def create_rate_limit_middleware(
    rate_limiter: RateLimiter,
    identify_by: str = "user"
) -> RateLimitMiddleware:
    """
    Create rate limit middleware

    Args:
        rate_limiter: Rate limiter instance
        identify_by: How to identify clients

    Returns:
        RateLimitMiddleware instance
    """
    return RateLimitMiddleware(rate_limiter=rate_limiter, identify_by=identify_by)

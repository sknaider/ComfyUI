"""
Audit Middleware
Request auditing and logging
"""
import logging
import time
import json
from aiohttp import web
from typing import Optional
from enterprise.observability import get_logger

logger = get_logger(__name__)


class AuditMiddleware:
    """
    Audit middleware for aiohttp

    Features:
    - Request/response logging
    - Timing information
    - User tracking
    - Sensitive data redaction
    """

    def __init__(
        self,
        log_request_body: bool = False,
        log_response_body: bool = False,
        sensitive_headers: Optional[list] = None
    ):
        """
        Initialize audit middleware

        Args:
            log_request_body: Log request body
            log_response_body: Log response body
            sensitive_headers: Headers to redact
        """
        self.log_request_body = log_request_body
        self.log_response_body = log_response_body
        self.sensitive_headers = sensitive_headers or [
            "authorization",
            "x-api-key",
            "cookie",
            "set-cookie"
        ]

    @web.middleware
    async def middleware(self, request: web.Request, handler):
        """Audit middleware"""

        start_time = time.time()

        # Get user info
        user = request.get("user", {})
        user_id = user.get("user_id", "anonymous")

        # Log request
        request_data = {
            "method": request.method,
            "path": request.path,
            "query": dict(request.query),
            "headers": self._redact_headers(dict(request.headers)),
            "remote_ip": request.remote,
            "user_id": user_id
        }

        if self.log_request_body and request.can_read_body:
            try:
                body = await request.text()
                if body:
                    request_data["body"] = self._redact_body(body)
            except:
                pass

        logger.info(
            f"{request.method} {request.path}",
            **request_data
        )

        # Execute handler
        try:
            response = await handler(request)

            # Log response
            duration_ms = (time.time() - start_time) * 1000

            response_data = {
                "status_code": response.status,
                "duration_ms": round(duration_ms, 2),
                "user_id": user_id
            }

            if self.log_response_body and hasattr(response, "body"):
                try:
                    body = response.body.decode("utf-8")
                    response_data["body"] = self._redact_body(body)
                except:
                    pass

            logger.info(
                f"{request.method} {request.path} - {response.status} ({duration_ms:.2f}ms)",
                **response_data
            )

            # Add timing header
            response.headers["X-Response-Time"] = f"{duration_ms:.2f}ms"

            return response

        except Exception as e:
            # Log error
            duration_ms = (time.time() - start_time) * 1000

            logger.error(
                f"{request.method} {request.path} - ERROR ({duration_ms:.2f}ms)",
                exc_info=True,
                **{
                    "error": str(e),
                    "duration_ms": round(duration_ms, 2),
                    "user_id": user_id
                }
            )

            raise

    def _redact_headers(self, headers: dict) -> dict:
        """Redact sensitive headers"""
        redacted = {}

        for key, value in headers.items():
            if key.lower() in self.sensitive_headers:
                redacted[key] = "***REDACTED***"
            else:
                redacted[key] = value

        return redacted

    def _redact_body(self, body: str) -> str:
        """Redact sensitive data from body"""
        try:
            # Try to parse as JSON
            data = json.loads(body)

            # Redact sensitive keys
            sensitive_keys = ["password", "token", "secret", "api_key", "private_key"]

            def redact_dict(d):
                if isinstance(d, dict):
                    return {
                        k: "***REDACTED***" if k.lower() in sensitive_keys else redact_dict(v)
                        for k, v in d.items()
                    }
                elif isinstance(d, list):
                    return [redact_dict(item) for item in d]
                else:
                    return d

            redacted = redact_dict(data)
            return json.dumps(redacted)

        except:
            # Not JSON, return truncated
            max_length = 1000
            if len(body) > max_length:
                return body[:max_length] + "... (truncated)"
            return body


def create_audit_middleware(
    log_request_body: bool = False,
    log_response_body: bool = False
) -> AuditMiddleware:
    """
    Create audit middleware

    Args:
        log_request_body: Log request body
        log_response_body: Log response body

    Returns:
        AuditMiddleware instance
    """
    return AuditMiddleware(
        log_request_body=log_request_body,
        log_response_body=log_response_body
    )

"""
Authentication Middleware
JWT and API key authentication for aiohttp
"""
import logging
from aiohttp import web
from typing import Optional, List
from enterprise.auth import JWTManager, APIKeyManager
from enterprise.errors import AuthenticationError, AuthorizationError

logger = logging.getLogger(__name__)


class AuthMiddleware:
    """
    Authentication middleware for aiohttp

    Features:
    - JWT token authentication
    - API key authentication
    - Public endpoint exemptions
    - User context injection
    """

    def __init__(
        self,
        jwt_manager: JWTManager,
        api_key_manager: Optional[APIKeyManager] = None,
        public_paths: Optional[List[str]] = None
    ):
        """
        Initialize auth middleware

        Args:
            jwt_manager: JWT manager instance
            api_key_manager: Optional API key manager
            public_paths: List of public paths (no auth required)
        """
        self.jwt_manager = jwt_manager
        self.api_key_manager = api_key_manager
        self.public_paths = public_paths or [
            "/health",
            "/ready",
            "/metrics",
            "/docs",
            "/openapi.json"
        ]

    @web.middleware
    async def middleware(self, request: web.Request, handler):
        """Authentication middleware"""

        # Skip auth for public paths
        if request.path in self.public_paths:
            return await handler(request)

        # Try to get authentication
        user_context = await self._authenticate(request)

        if user_context is None:
            raise AuthenticationError("Authentication required")

        # Inject user context into request
        request["user"] = user_context

        return await handler(request)

    async def _authenticate(self, request: web.Request) -> Optional[dict]:
        """
        Authenticate request

        Args:
            request: HTTP request

        Returns:
            User context or None
        """
        # Try JWT authentication
        auth_header = request.headers.get("Authorization")
        if auth_header and auth_header.startswith("Bearer "):
            token = auth_header[7:]  # Remove "Bearer "

            try:
                payload = self.jwt_manager.verify_token(token, token_type="access")
                return {
                    "user_id": payload["sub"],
                    "email": payload.get("email"),
                    "roles": payload.get("roles", []),
                    "auth_type": "jwt"
                }
            except Exception as e:
                logger.warning(f"JWT authentication failed: {str(e)}")

        # Try API key authentication
        api_key = request.headers.get("X-API-Key")
        if api_key and self.api_key_manager:
            api_key_obj = self.api_key_manager.validate_api_key(api_key)

            if api_key_obj:
                return {
                    "user_id": api_key_obj.user_id,
                    "api_key_id": api_key_obj.key_id,
                    "permissions": api_key_obj.permissions,
                    "auth_type": "api_key"
                }

        return None


def create_auth_middleware(
    jwt_manager: JWTManager,
    api_key_manager: Optional[APIKeyManager] = None,
    public_paths: Optional[List[str]] = None
) -> AuthMiddleware:
    """
    Create authentication middleware

    Args:
        jwt_manager: JWT manager
        api_key_manager: Optional API key manager
        public_paths: Public paths

    Returns:
        AuthMiddleware instance
    """
    return AuthMiddleware(
        jwt_manager=jwt_manager,
        api_key_manager=api_key_manager,
        public_paths=public_paths
    )

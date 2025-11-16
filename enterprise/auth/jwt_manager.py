"""
JWT Authentication Manager
Handles token generation, validation, and refresh tokens
"""
import jwt
import secrets
from datetime import datetime, timedelta
from typing import Dict, Optional, Any
from dataclasses import dataclass
import logging

logger = logging.getLogger(__name__)


@dataclass
class TokenPair:
    """Access and refresh token pair"""
    access_token: str
    refresh_token: str
    expires_in: int
    token_type: str = "Bearer"


class JWTManager:
    """
    Enterprise JWT Manager with refresh tokens and revocation support

    Features:
    - Access and refresh tokens
    - Token revocation
    - Configurable expiration
    - Algorithm flexibility (HS256, RS256)
    """

    def __init__(
        self,
        secret_key: str,
        algorithm: str = "HS256",
        access_token_expire_minutes: int = 30,
        refresh_token_expire_days: int = 7,
        issuer: str = "comfyui-enterprise"
    ):
        """
        Initialize JWT Manager

        Args:
            secret_key: Secret key for signing tokens
            algorithm: JWT algorithm (HS256, RS256, etc.)
            access_token_expire_minutes: Access token expiration in minutes
            refresh_token_expire_days: Refresh token expiration in days
            issuer: Token issuer identifier
        """
        self.secret_key = secret_key
        self.algorithm = algorithm
        self.access_token_expire_minutes = access_token_expire_minutes
        self.refresh_token_expire_days = refresh_token_expire_days
        self.issuer = issuer

        # In-memory token revocation list (replace with Redis in production)
        self._revoked_tokens: set = set()

        # Track refresh tokens (replace with database in production)
        self._refresh_tokens: Dict[str, Dict[str, Any]] = {}

    def create_access_token(
        self,
        user_id: str,
        email: Optional[str] = None,
        roles: Optional[list] = None,
        additional_claims: Optional[Dict] = None
    ) -> str:
        """
        Create JWT access token

        Args:
            user_id: User identifier
            email: User email (optional)
            roles: User roles (optional)
            additional_claims: Additional JWT claims

        Returns:
            Encoded JWT token
        """
        now = datetime.utcnow()
        expires = now + timedelta(minutes=self.access_token_expire_minutes)

        payload = {
            "sub": user_id,
            "iat": now,
            "exp": expires,
            "nbf": now,
            "iss": self.issuer,
            "type": "access"
        }

        if email:
            payload["email"] = email

        if roles:
            payload["roles"] = roles

        if additional_claims:
            payload.update(additional_claims)

        token = jwt.encode(payload, self.secret_key, algorithm=self.algorithm)

        logger.info(f"Created access token for user {user_id}, expires at {expires}")

        return token

    def create_refresh_token(self, user_id: str) -> str:
        """
        Create refresh token

        Args:
            user_id: User identifier

        Returns:
            Refresh token
        """
        now = datetime.utcnow()
        expires = now + timedelta(days=self.refresh_token_expire_days)

        # Generate secure random token
        token_id = secrets.token_urlsafe(32)

        payload = {
            "sub": user_id,
            "iat": now,
            "exp": expires,
            "iss": self.issuer,
            "type": "refresh",
            "jti": token_id
        }

        token = jwt.encode(payload, self.secret_key, algorithm=self.algorithm)

        # Store refresh token metadata
        self._refresh_tokens[token_id] = {
            "user_id": user_id,
            "created_at": now,
            "expires_at": expires,
            "revoked": False
        }

        logger.info(f"Created refresh token for user {user_id}, expires at {expires}")

        return token

    def create_token_pair(
        self,
        user_id: str,
        email: Optional[str] = None,
        roles: Optional[list] = None
    ) -> TokenPair:
        """
        Create both access and refresh tokens

        Args:
            user_id: User identifier
            email: User email
            roles: User roles

        Returns:
            TokenPair with access and refresh tokens
        """
        access_token = self.create_access_token(user_id, email, roles)
        refresh_token = self.create_refresh_token(user_id)

        return TokenPair(
            access_token=access_token,
            refresh_token=refresh_token,
            expires_in=self.access_token_expire_minutes * 60
        )

    def verify_token(self, token: str, token_type: str = "access") -> Dict[str, Any]:
        """
        Verify and decode JWT token

        Args:
            token: JWT token to verify
            token_type: Expected token type (access or refresh)

        Returns:
            Decoded token payload

        Raises:
            jwt.ExpiredSignatureError: Token has expired
            jwt.InvalidTokenError: Token is invalid
            ValueError: Token type mismatch or token revoked
        """
        try:
            payload = jwt.decode(
                token,
                self.secret_key,
                algorithms=[self.algorithm],
                options={"verify_signature": True}
            )

            # Verify token type
            if payload.get("type") != token_type:
                raise ValueError(f"Invalid token type. Expected {token_type}, got {payload.get('type')}")

            # Check if token is revoked
            token_id = payload.get("jti")
            if token_id and token_id in self._revoked_tokens:
                raise ValueError("Token has been revoked")

            # Check refresh token status
            if token_type == "refresh" and token_id:
                refresh_info = self._refresh_tokens.get(token_id)
                if refresh_info and refresh_info.get("revoked"):
                    raise ValueError("Refresh token has been revoked")

            return payload

        except jwt.ExpiredSignatureError:
            logger.warning(f"Token expired for token type {token_type}")
            raise
        except jwt.InvalidTokenError as e:
            logger.error(f"Invalid token: {str(e)}")
            raise

    def refresh_access_token(self, refresh_token: str) -> TokenPair:
        """
        Generate new access token using refresh token

        Args:
            refresh_token: Valid refresh token

        Returns:
            New token pair

        Raises:
            ValueError: Invalid refresh token
        """
        payload = self.verify_token(refresh_token, token_type="refresh")
        user_id = payload["sub"]

        # Create new token pair
        return self.create_token_pair(user_id)

    def revoke_token(self, token: str) -> bool:
        """
        Revoke a token (add to blacklist)

        Args:
            token: Token to revoke

        Returns:
            True if revoked successfully
        """
        try:
            payload = jwt.decode(
                token,
                self.secret_key,
                algorithms=[self.algorithm],
                options={"verify_signature": True, "verify_exp": False}
            )

            token_id = payload.get("jti")
            if token_id:
                self._revoked_tokens.add(token_id)

                # Mark refresh token as revoked
                if token_id in self._refresh_tokens:
                    self._refresh_tokens[token_id]["revoked"] = True

                logger.info(f"Revoked token {token_id[:8]}... for user {payload.get('sub')}")
                return True

            return False

        except jwt.InvalidTokenError as e:
            logger.error(f"Failed to revoke token: {str(e)}")
            return False

    def revoke_user_tokens(self, user_id: str) -> int:
        """
        Revoke all tokens for a user

        Args:
            user_id: User identifier

        Returns:
            Number of tokens revoked
        """
        revoked_count = 0

        # Revoke all refresh tokens for user
        for token_id, info in self._refresh_tokens.items():
            if info["user_id"] == user_id and not info["revoked"]:
                info["revoked"] = True
                self._revoked_tokens.add(token_id)
                revoked_count += 1

        logger.info(f"Revoked {revoked_count} tokens for user {user_id}")

        return revoked_count

    def cleanup_expired_tokens(self) -> int:
        """
        Remove expired tokens from revocation list and refresh token storage

        Returns:
            Number of tokens cleaned up
        """
        now = datetime.utcnow()
        cleaned = 0

        # Clean up expired refresh tokens
        expired_tokens = [
            token_id for token_id, info in self._refresh_tokens.items()
            if info["expires_at"] < now
        ]

        for token_id in expired_tokens:
            del self._refresh_tokens[token_id]
            self._revoked_tokens.discard(token_id)
            cleaned += 1

        logger.info(f"Cleaned up {cleaned} expired tokens")

        return cleaned
